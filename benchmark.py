import time
import json
import re
from agents import validate_json_response

def benchmark():
    sample_dirty_json = """```json
    {
        "tasks": [
            {
                "id": "task_1",
                "title": "Task name", // This is a single line comment
                "estimated_hours": 8,
                "dependencies": []
            },
            {
                "id": "task_2",
                "title": "Task name 2", // Another comment
                "estimated_hours": 4
            }
        ],
    }
    ```"""

    # Ensure it works once
    try:
        validate_json_response(sample_dirty_json)
    except Exception as e:
        print(f"Initial Error: {e}")
        return

    start_time = time.time()
    for _ in range(100000):
        try:
            validate_json_response(sample_dirty_json)
        except Exception as e:
            print(f"Error: {e}")
            break
    end_time = time.time()
    print(f"Time taken for 100,000 iterations: {end_time - start_time:.4f} seconds")

if __name__ == "__main__":
    benchmark()
