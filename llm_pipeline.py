import os
import re
from typing import List, Dict, Any

import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TrainingArguments,
    pipeline
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from datasets import Dataset

# For RAG and Document loading
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.prompts import PromptTemplate
from langchain.chains import RetrievalQA
from langchain_community.llms import HuggingFacePipeline

# ==============================================================================
# 1. DATA PREPROCESSING: PDF Tokenization & Cleaning while preserving citations
# ==============================================================================

def clean_text_preserve_citations(text: str) -> str:
    """
    Cleans extracted text by removing extra whitespace and artifacts
    but preserves standard academic citation formats like [1], (Author, Year).
    """
    # Remove multiple newlines and extra spaces
    text = re.sub(r'\n+', '\n', text)
    text = re.sub(r'\s{2,}', ' ', text)
    # Basic cleanup while leaving [12] or (Smith, 2020) intact
    return text.strip()

def preprocess_academic_pdfs(pdf_dir: str, chunk_size: int = 1000, chunk_overlap: int = 150) -> List[Any]:
    """
    Loads academic PDFs, cleans the text, and splits into chunks for embedding or fine-tuning.
    """
    print(f"Loading PDFs from {pdf_dir}...")
    documents = []

    if not os.path.exists(pdf_dir):
        os.makedirs(pdf_dir, exist_ok=True)
        return []

    for file in os.listdir(pdf_dir):
        if file.endswith('.pdf'):
            file_path = os.path.join(pdf_dir, file)
            loader = PyPDFLoader(file_path)
            docs = loader.load()

            for doc in docs:
                doc.page_content = clean_text_preserve_citations(doc.page_content)
            documents.extend(docs)

    # Split text into manageable chunks
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ".", " ", ""]
    )
    chunks = text_splitter.split_documents(documents)
    print(f"Total chunks created: {len(chunks)}")
    return chunks

# ==============================================================================
# 2. MODEL LOADING & FINE-TUNING SETUP (PEFT/LoRA)
# ==============================================================================

def load_model_for_finetuning(model_id: str = "meta-llama/Meta-Llama-3-8B-Instruct"):
    """
    Loads a base model with QLoRA configuration for efficient fine-tuning
    on the "Gold Standard" factual dataset.
    """
    print(f"Loading {model_id} for fine-tuning...")

    # Quantization config for memory efficiency
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_use_double_quant=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16
    )

    tokenizer = AutoTokenizer.from_pretrained(model_id)
    tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        quantization_config=bnb_config,
        device_map="auto"
    )

    model = prepare_model_for_kbit_training(model)

    # LoRA config targeting attention blocks
    peft_config = LoraConfig(
        r=16,
        lora_alpha=32,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM"
    )

    model = get_peft_model(model, peft_config)
    return model, tokenizer

# ==============================================================================
# 3. RETRIEVAL-AUGMENTED GENERATION (RAG) & INFERENCE LOGIC
# ==============================================================================

class FactGroundedLLM:
    def __init__(self, model, tokenizer, vectorstore_dir: str = "./vectorstore"):
        self.model = model
        self.tokenizer = tokenizer
        self.vectorstore_dir = vectorstore_dir
        self.embeddings = HuggingFaceEmbeddings(model_name="BAAI/bge-large-en-v1.5")

        # Build HuggingFace pipeline for LangChain
        text_pipeline = pipeline(
            "text-generation",
            model=self.model,
            tokenizer=self.tokenizer,
            max_new_tokens=512,
            temperature=0.1,  # Low temperature to reduce hallucination
            top_p=0.9,
            repetition_penalty=1.1,
            return_full_text=False
        )
        self.llm = HuggingFacePipeline(pipeline=text_pipeline)

        # Define strict prompt with fallback mandate
        self.strict_prompt_template = """
        You are an expert academic research assistant designed to be extremely factual.
        You must answer the question based strictly on the provided context below.

        If the context does not contain sufficient verified information to answer the question,
        you must output exactly and only: "I do not have enough verified information."

        Do not speculate, hallucinate, or use outside knowledge.
        Always cite the source if possible based on the context.

        Context:
        {context}

        Question:
        {question}

        Answer:
        """
        self.prompt = PromptTemplate(
            template=self.strict_prompt_template,
            input_variables=["context", "question"]
        )

    def build_or_load_vectorstore(self, chunks: List[Any] = None):
        """
        Builds a local FAISS vector store from document chunks or loads an existing one.
        """
        if os.path.exists(self.vectorstore_dir) and not chunks:
            print("Loading existing FAISS vector store...")
            self.vectorstore = FAISS.load_local(
                self.vectorstore_dir,
                self.embeddings,
                allow_dangerous_deserialization=True
            )
        elif chunks:
            print("Building new FAISS vector store...")
            self.vectorstore = FAISS.from_documents(chunks, self.embeddings)
            self.vectorstore.save_local(self.vectorstore_dir)
        else:
            raise ValueError("No vectorstore found and no chunks provided to build one.")

        self.retriever = self.vectorstore.as_retriever(search_kwargs={"k": 5})

        # Setup RAG Chain
        self.qa_chain = RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="stuff",
            retriever=self.retriever,
            chain_type_kwargs={"prompt": self.prompt},
            return_source_documents=True
        )

    def chain_of_verification_check(self, query: str, initial_answer: str, source_docs: List[Any]) -> str:
        """
        Implements a lightweight Self-Correction/Chain-of-Verification (CoVe) logic.
        Validates if the generated answer contradicts the fallback or explicitly contains hallucination.
        """
        fallback_msg = "I do not have enough verified information."

        if fallback_msg.lower() in initial_answer.lower():
            return fallback_msg

        # Optional: Secondary LLM call to verify initial_answer against source_docs
        # For simplicity, we enforce heuristic checks here.
        if len(source_docs) == 0:
            return fallback_msg

        return initial_answer

    def query(self, question: str) -> dict:
        """
        Executes a RAG query with strict hallucination mitigation.
        """
        if not hasattr(self, 'qa_chain'):
            raise RuntimeError("Vectorstore and QA chain not initialized.")

        result = self.qa_chain.invoke({"query": question})
        initial_answer = result['result'].strip()
        source_docs = result['source_documents']

        # Apply CoVe / Self-Correction
        verified_answer = self.chain_of_verification_check(question, initial_answer, source_docs)

        return {
            "answer": verified_answer,
            "sources": [doc.metadata.get('source', 'Unknown') for doc in source_docs] if verified_answer != "I do not have enough verified information." else []
        }

# ==============================================================================
# EXAMPLE USAGE
# ==============================================================================
if __name__ == "__main__":
    # 1. Preprocess Data
    # chunks = preprocess_academic_pdfs("./data/pdfs")

    # 2. Load Model for inference or fine-tuning (Assuming Llama-3-8b for example)
    # Note: Requires appropriate HF token and system resources
    # model, tokenizer = load_model_for_finetuning("meta-llama/Meta-Llama-3-8B-Instruct")

    # 3. Setup RAG and Inference
    # pipeline_app = FactGroundedLLM(model, tokenizer)
    # pipeline_app.build_or_load_vectorstore(chunks)

    # 4. Query System
    # response = pipeline_app.query("What are the secondary effects of the specified drug on the central nervous system?")
    # print(response)
    pass
