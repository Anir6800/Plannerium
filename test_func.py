import utils
import json

def test_html_gen():
    # very simple test to ensure no crashes or missing data
    project_data = {
        "project_name": "Test",
        "tasks": [{"title": "Task 1", "estimated_hours": 2, "priority_label": "High", "dependencies": []}],
        "schedule": [{"week_start": "2023-01-01", "week_number": 1, "tasks": [{"task_title": "T1", "hours_assigned": 2}]}],
        "risks": [{"description": "Risk 1", "severity": "High"}],
        "optimizations": [{"title": "Opt 1", "category": "Time"}],
        "time_tracking": {}
    }

    html1 = utils.create_pdf_html(project_data)
    html2 = utils.create_comprehensive_pdf_html(project_data)

    assert "Task 1" in html1
    assert "Risk 1" in html1
    assert "Opt 1" in html1

    assert "Task 1" in html2
    print("Tests pass!")

test_html_gen()
