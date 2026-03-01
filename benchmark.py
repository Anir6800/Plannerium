import time
import utils

# Create a massive project_data payload
tasks = [{"title": f"Task {i}", "milestone": f"M{i%10}", "estimated_hours": 5, "priority_label": "High", "dependencies": [f"Task {i-1}"]} for i in range(10000)]
schedule = [{"week_start": "2023-01-01", "week_number": i, "tasks": [{"task_title": f"Task {i}", "milestone": "M1", "hours_assigned": 5}]} for i in range(10000)]
risks = [{"description": f"Risk {i}", "probability": "High", "impact": "High", "severity": "High", "mitigation": "Mitigate"} for i in range(10000)]
optimizations = [{"title": f"Opt {i}", "category": "Time", "description": "Desc", "impact": "High"} for i in range(10000)]

project_data = {
    "project_name": "Test Project",
    "tasks": tasks,
    "schedule": schedule,
    "risks": risks,
    "optimizations": optimizations,
    "time_tracking": {"taskTimers": {}, "actualTimes": {}},
    "deadline": "2023-12-31"
}

start = time.perf_counter()
for _ in range(10):
    utils.create_pdf_html(project_data)
end = time.perf_counter()
print(f"create_pdf_html Baseline: {end - start:.4f} seconds")

# We skip create_comprehensive_pdf_html for now as it has a syntax error that I'll fix later
# or not depending on if it's the target. Wait, the issue mentioned utils.py:233
