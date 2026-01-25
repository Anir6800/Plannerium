import json
import re
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any

def validate_json_response(response_text: str) -> Dict[str, Any]:
    """Validate and parse JSON response from Gemini with aggressive cleaning for common AI issues."""
    try:
        # 1. Extraction from Markdown code blocks
        json_str = response_text.strip()
        if '```json' in response_text:
            json_str = response_text.split('```json')[1].split('```')[0].strip()
        elif '```' in response_text:
            json_str = response_text.split('```')[1].split('```')[0].strip()
        
        # 2. Aggressive Cleaning
        # Remove trailing commas in objects and arrays
        json_str = re.sub(r',\s*([\]}])', r'\1', json_str)
        # Remove single-line comments (// comment)
        json_str = re.sub(r'^\s*//.*|(?<=\s)//.*', '', json_str, flags=re.MULTILINE)
        # Remove common non-json prefixes/suffixes if any
        if not json_str.startswith('{'):
            start_idx = json_str.find('{')
            if start_idx != -1:
                json_str = json_str[start_idx:]
        if not json_str.endswith('}'):
            end_idx = json_str.rfind('}')
            if end_idx != -1:
                json_str = json_str[:end_idx+1]

        return json.loads(json_str)
    except (json.JSONDecodeError, IndexError, ValueError) as e:
        # Log the raw text for debugging if needed (app log will catch the raised error)
        print(f"DEBUG: Failed to parse JSON. Raw text excerpt: {response_text[:200]}...")
        raise ValueError(f"Invalid JSON response: {e}")

def generate_with_retry(client, model: str, prompt: str, retries: int = 5, initial_delay: int = 5):
    """Generate content with retry logic for rate limits (429)."""
    delay = initial_delay
    for attempt in range(retries):
        try:
            return client.models.generate_content(model=model, contents=prompt)
        except Exception as e:
            error_str = str(e)
            if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str or "503" in error_str:
                # Try to find strict wait time in error message
                wait_match = re.search(r'retry in (\d+(\.\d+)?)s', error_str)
                if wait_match:
                    wait_time = float(wait_match.group(1)) + 1.0 # Add 1s buffer
                    print(f"DEBUG: Rate limit hit. API requested wait of {wait_time:.2f}s...")
                    time.sleep(wait_time)
                    continue
                
                if attempt < retries - 1:
                    print(f"DEBUG: Rate limit hit. Retrying in {delay}s...")
                    time.sleep(delay)
                    delay *= 2  # Exponential backoff
                    continue
            raise e

def decomposition_agent(goal: str, start_date: str, deadline: str, hours_per_week: int, model: str, client) -> Dict[str, Any]:
    """
    Agent 1: Break down the goal into milestones, tasks, estimated hours, and dependencies.
    """
    prompt = f"""You are a project decomposition expert. Break down the following goal into a structured project plan.

Goal: {goal}
Start Date: {start_date}
Deadline: {deadline}
Available Hours per Week: {hours_per_week}

Return a JSON object with this exact structure:
{{
  "tasks": [
    {{
      "id": "task_1",
      "title": "Task name",
      "description": "Detailed description",
      "milestone": "Milestone name",
      "estimated_hours": 8,
      "dependencies": [],
      "deliverable": "What will be delivered",
      "task_type": "Standard" 
    }}
  ],
  "milestones": [
    {{
      "name": "Milestone name",
      "description": "Milestone description",
      "target_date": "YYYY-MM-DD"
    }}
  ]
}}

Requirements:
- Create 8-15 tasks that comprehensively cover the goal
- Each task should be specific and actionable
- Include realistic time estimates (total should fit within the timeline)
- Identify dependencies between tasks
- Group tasks into logical milestones
- Assign a "task_type" to each task based on complexity: "Micro" (1-2h), "Minor" (3-5h), "Standard" (6-12h), "Major" (13-24h).
- Ensure tasks can be completed by one person working {hours_per_week} hours per week.
- IMPORTANT: DO NOT include any comments, trailing commas, or markdown outside the code block. Return ONLY valid JSON.
"""

    response = generate_with_retry(client, model, prompt)
    return validate_json_response(response.text)

def prioritization_agent(tasks: List[Dict[str, Any]], model: str, client) -> List[Dict[str, Any]]:
    """
    Agent 2: Score each task based on impact, urgency, and effort. Assign priority labels.
    """
    tasks_json = json.dumps(tasks, indent=2)
    
    prompt = f"""You are a task prioritization expert. Analyze these tasks and assign priority scores.

Tasks:
{tasks_json}

For each task, evaluate:
1. Impact (1-10): How much this task contributes to the overall goal
2. Urgency (1-10): How time-sensitive this task is
3. Effort (1-10): How much work this task requires (higher = more effort)

Return the tasks with added priority fields:
{{
  "tasks": [
    {{
      "id": "task_1",
      "title": "Task name",
      "description": "Task description",
      "milestone": "Milestone name", 
      "estimated_hours": 8,
      "dependencies": [],
      "deliverable": "What will be delivered",
      "impact_score": 8,
      "urgency_score": 7,
      "effort_score": 6,
      "priority_score": 21,
      "priority_label": "High"
    }}
  ]
}}

Priority Score = Impact + Urgency + (10 - Effort)
Priority Labels:
- High: Score 22-30
- Medium: Score 15-21  
- Low: Score 3-14

Keep all original task fields and add the new priority fields.
IMPORTANT: DO NOT include any comments, trailing commas, or markdown outside the code block. Return ONLY valid JSON.
"""

    response = generate_with_retry(client, model, prompt)
    result = validate_json_response(response.text)
    return result.get('tasks', [])

def scheduling_agent(tasks: List[Dict[str, Any]], start_date: str, deadline: str, hours_per_week: int, model: str, client) -> List[Dict[str, Any]]:
    """
    Agent 3: Create week-by-week schedule respecting available hours and dependencies.
    """
    tasks_json = json.dumps(tasks, indent=2)
    
    prompt = f"""You are a project scheduling expert. Create a week-by-week schedule for these tasks.

Tasks:
{tasks_json}
Start Date: {start_date}
Deadline: {deadline}
Available Hours per Week: {hours_per_week}

Create a schedule that:
1. Respects task dependencies
2. Doesn't exceed {hours_per_week} hours per week
3. Spreads work evenly across weeks
4. Meets the deadline

Return a JSON object:
{{
  "schedule": [
    {{
      "week_start": "YYYY-MM-DD",
      "week_number": 1,
      "hours_planned": 15,
      "tasks": [
        {{
          "task_id": "task_1",
          "task_title": "Task name",
          "hours_assigned": 8,
          "milestone": "Milestone name"
        }}
      ]
    }}
  ]
}}

Schedule Requirements:
- Create weekly entries from start date to deadline
- Assign specific hours to specific tasks each week
- Ensure no week exceeds {hours_per_week} hours
- Respect task dependencies (don't schedule dependent tasks before prerequisites)
- Include week numbers and dates
IMPORTANT: DO NOT include any comments, trailing commas, or markdown outside the code block. Return ONLY valid JSON.
"""

    response = generate_with_retry(client, model, prompt)
    result = validate_json_response(response.text)
    return result.get('schedule', [])

def risk_analysis_agent(tasks: List[Dict[str, Any]], schedule: List[Dict[str, Any]], model: str, client) -> List[Dict[str, Any]]:
    """
    Agent 4: Identify top risks with severity levels and mitigation strategies.
    """
    tasks_json = json.dumps(tasks, indent=2)
    schedule_json = json.dumps(schedule, indent=2)
    
    prompt = f"""You are a risk analysis expert. Identify potential risks for this project.

Tasks:
{tasks_json}
Schedule:
{schedule_json}

Identify 5-8 specific risks that could impact this project. For each risk, provide:
- Risk description
- Probability (High/Medium/Low)
- Impact (High/Medium/Low)
- Severity (High/Medium/Low based on probability + impact)
- Mitigation strategy

Return a JSON object:
{{
  "risks": [
    {{
      "id": "risk_1",
      "description": "Technical complexity may cause delays",
      "probability": "Medium",
      "impact": "High",
      "severity": "High",
      "mitigation": "Break down complex tasks earlier, allocate buffer time"
    }}
  ]
}}

Focus on realistic, specific risks that could actually occur during project execution.
IMPORTANT: DO NOT include any comments, trailing commas, or markdown outside the code block. Return ONLY valid JSON.
"""

    response = generate_with_retry(client, model, prompt)
    result = validate_json_response(response.text)
    return result.get('risks', [])

def optimization_agent(tasks: List[Dict[str, Any]], schedule: List[Dict[str, Any]], risks: List[Dict[str, Any]], model: str, client) -> List[Dict[str, Any]]:
    """
    Agent 5: Suggest optimizations for scope, timeline, and task organization.
    """
    tasks_json = json.dumps(tasks, indent=2)
    schedule_json = json.dumps(schedule, indent=2)
    risks_json = json.dumps(risks, indent=2)
    
    prompt = f"""You are a project optimization expert. Analyze this project and suggest improvements.

Tasks:
{tasks_json}
Schedule:
{schedule_json}
Risks:
{risks_json}

Provide specific, actionable optimizations in these categories:
1. Scope Reduction - Ways to simplify or reduce project scope
2. Timeline Adjustment - Ways to optimize the schedule
3. Task Reordering - Better ways to sequence tasks
4. Task Compression - Ways to combine or streamline tasks
5. Resource Optimization - Better use of available hours

Return a JSON object:
{{
  "optimizations": [
    {{
      "category": "Scope Reduction",
      "title": "Simplify authentication system",
      "description": "Instead of building custom auth, use a third-party service",
      "impact": "Saves 16 hours, reduces risk",
      "priority": "High"
    }}
  ]
}}

Provide 8-12 specific optimizations that would meaningfully improve the project plan.
IMPORTANT: DO NOT include any comments, trailing commas, or markdown outside the code block. Return ONLY valid JSON.
"""

    response = generate_with_retry(client, model, prompt)
    result = validate_json_response(response.text)
    return result.get('optimizations', [])

def summary_agent(goal: str, tasks: List[Dict[str, Any]], risks: List[Dict[str, Any]], model: str, client) -> str:
    """
    Agent 6: Generate an executive summary of the project plan.
    """
    tasks_json = json.dumps(tasks, indent=2)
    risks_json = json.dumps(risks, indent=2)

    prompt = f"""You are a project executive summarizer. Create a concise executive summary for this project.

Goal: {goal}

Tasks:
{tasks_json}

Risks:
{risks_json}

Write a 2-3 paragraph executive summary that covers:
1. The project's main objective and scope
2. Key milestones and deliverables
3. Critical risks and mitigation strategies
4. Expected outcome

Return a JSON object:
{{
  "summary": "The project aims to..."
}}

IMPORTANT: DO NOT include any comments, trailing commas, or markdown outside the code block. Return ONLY valid JSON.
"""

    response = generate_with_retry(client, model, prompt)
    result = validate_json_response(response.text)
    return result.get('summary', '')

def run_planning_pipeline(goal: str, start_date: str, deadline: str, hours_per_week: int, model: str, client, progress_callback=None) -> Dict[str, Any]:
    """
    Run the complete 5-agent planning pipeline with timing and progress tracking.
    """
    try:
        agent_times = {}
        total_start_time = time.time()
        
        # Agent 1: Decomposition
        if progress_callback:
            progress_callback("🧠 Decomposition Agent: Breaking down your goal...", 10)
        start_time = time.time()
        decomposition_result = decomposition_agent(goal, start_date, deadline, hours_per_week, model, client)
        tasks = decomposition_result.get('tasks', [])
        agent_times['decomposition'] = time.time() - start_time
        
        # Agent 2: Prioritization
        if progress_callback:
            progress_callback("⚡ Prioritization Agent: Scoring tasks by impact and urgency...", 30)
        start_time = time.time()
        prioritized_tasks = prioritization_agent(tasks, model, client)
        agent_times['prioritization'] = time.time() - start_time
        
        # Agent 3: Scheduling
        if progress_callback:
            progress_callback("📅 Scheduling Agent: Creating your optimal timeline...", 50)
        start_time = time.time()
        schedule = scheduling_agent(prioritized_tasks, start_date, deadline, hours_per_week, model, client)
        agent_times['scheduling'] = time.time() - start_time
        
        # Agent 4: Risk Analysis
        if progress_callback:
            progress_callback("⚠️ Risk Analysis Agent: Identifying potential challenges...", 70)
        start_time = time.time()
        risks = risk_analysis_agent(prioritized_tasks, schedule, model, client)
        agent_times['risk_analysis'] = time.time() - start_time
        
        # Agent 5: Optimization
        if progress_callback:
            progress_callback("🔧 Optimization Agent: Finding improvements...", 85)
        start_time = time.time()
        optimizations = optimization_agent(prioritized_tasks, schedule, risks, model, client)
        agent_times['optimization'] = time.time() - start_time
        
        # Agent 6: Summary
        if progress_callback:
            progress_callback("📝 Summary Agent: Generating executive summary...", 95)
        start_time = time.time()
        summary = summary_agent(goal, prioritized_tasks, risks, model, client)
        agent_times['summary'] = time.time() - start_time

        total_time = time.time() - total_start_time
        
        # Compile final result
        result = {
            'goal': goal,
            'start_date': start_date,
            'deadline': deadline,
            'hours_per_week': hours_per_week,
            'tasks': prioritized_tasks,
            'schedule': schedule,
            'risks': risks,
            'optimizations': optimizations,
            'summary': summary,
            'generated_at': datetime.now().isoformat(),
            'performance_metrics': {
                'total_time': round(total_time, 2),
                'agent_times': {k: round(v, 2) for k, v in agent_times.items()},
                'total_tasks': len(prioritized_tasks),
                'total_schedule_weeks': len(schedule),
                'total_risks': len(risks),
                'total_optimizations': len(optimizations)
            }
        }
        
        return result
    
    except Exception as e:
        raise ValueError(f"Planning pipeline failed: {str(e)}")