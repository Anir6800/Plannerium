import time
import utils

# Create a massive project_data payload
tasks = [{"id": f"T{i}", "title": f"Task {i}", "milestone": f"M{i%10}", "estimated_hours": 5, "priority_label": "High", "dependencies": [f"Task {i-1}"]} for i in range(50000)]
schedule = [{"week_start": "2023-01-01", "week_number": i, "tasks": [{"task_title": f"Task {i}", "milestone": "M1", "hours_assigned": 5}]} for i in range(50000)]
risks = [{"description": f"Risk {i}", "probability": "High", "impact": "High", "severity": "High", "mitigation": "Mitigate"} for i in range(50000)]
optimizations = [{"title": f"Opt {i}", "category": "Time", "description": "Desc", "impact": "High"} for i in range(50000)]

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
utils.create_pdf_html(project_data)
end = time.perf_counter()
print(f"create_pdf_html Baseline: {end - start:.4f} seconds")

start = time.perf_counter()
utils.create_comprehensive_pdf_html(project_data)
end = time.perf_counter()
print(f"create_comprehensive_pdf_html Baseline: {end - start:.4f} seconds")
