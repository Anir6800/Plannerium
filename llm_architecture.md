# LLM Architecture for Extreme Factual Accuracy

This document outlines the architectural choices and methodologies employed to construct a Large Language Model (LLM) specialized for high-fidelity factual accuracy and zero hallucination, specifically focusing on verified academic and institutional sources.

## Core Architectural Pillars

### 1. Retrieval-Augmented Generation (RAG) Framework
The foundational architecture relies on a Retrieval-Augmented Generation (RAG) paradigm rather than purely relying on the model's parametric memory.
*   **Why:** Even highly fine-tuned models can hallucinate facts. By forcing the model to read and reason over explicitly provided documents (e.g., peer-reviewed papers tokenized via PyPDF), we ground its responses in a verified knowledge base.
*   **Implementation:** We utilize `langchain` and `HuggingFaceEmbeddings` (specifically `BAAI/bge-large-en-v1.5` for high-quality semantic retrieval) alongside a local `FAISS` vector store. The model is presented with a strict prompt template that binds its reasoning strictly to the provided context window.

### 2. Fine-Tuning Strategy (SFT / LoRA)
While RAG provides the *content*, Supervised Fine-Tuning (SFT) is necessary to adjust the model's *behavior*. We utilize Parameter-Efficient Fine-Tuning (PEFT) via QLoRA.
*   **Why:** Base models are typically trained to be helpful and chatty, which often leads to plausible but incorrect speculation when data is missing. We need to train the model on a "Gold Standard" dataset to prefer factual consistency over verbosity.
*   **Implementation:** We load a robust base model (e.g., Llama-3-8B-Instruct) in 4-bit precision and apply Low-Rank Adaptation (LoRA) to the attention modules (`q_proj`, `k_proj`, etc.). This allows us to fine-tune the model to understand complex academic terminology, maintain citation formatting, and adopt a highly cautious tone without requiring massive GPU clusters.
*   **Future Enhancement (DPO):** After initial SFT, Direct Preference Optimization (DPO) can be applied. We would construct paired responses (one factual, one hallucinated but plausible) and optimize the model to explicitly reject the hallucinated generation path.

### 3. Hallucination Mitigation Mechanisms

#### A. The "Out-of-Domain" Fallback Mandate
The most crucial rule enforced at the prompt level (and reinforced during SFT) is the strict fallback requirement.
*   **Implementation:** The system prompt explicitly dictates: *If the context does not contain sufficient verified information to answer the question, you must output exactly and only: "I do not have enough verified information."*
*   **Why:** This mathematically bounds the acceptable output space. The model is penalized during training if it attempts to guess outside the provided context.

#### B. Chain-of-Verification (CoVe) / Self-Correction Logic
To add a secondary layer of defense against hallucination, a lightweight verification step is introduced post-generation.
*   **Implementation:** The `chain_of_verification_check` function acts as a programmatic gatekeeper. In a full production environment, this would involve a secondary LLM call (or a multi-turn self-reflection loop by the primary model) asking: *"Does the generated answer logically contradict the source context, or does it state facts not present in the sources?"*
*   **Why:** RAG chains can sometimes retrieve irrelevant documents, or the LLM might misinterpret a dense academic paragraph. CoVe forces the system to double-check its work before delivering the final payload to the user.

## Conclusion
By combining the grounding power of RAG, the behavioral shaping of LoRA-based SFT, strict prompt engineering mandates, and programmatic post-verification (CoVe), this architecture significantly reduces the probability of hallucination, ensuring outputs are reliable enough for stringent academic or institutional review.
