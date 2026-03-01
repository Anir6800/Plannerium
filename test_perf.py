import time
import timeit
import json

from utils import calculate_time_statistics

# Create mock project data
tasks = [{'id': f'task_{i}', 'estimated_hours': 2} for i in range(10000)]
time_tracking = {
    'taskTimers': {
        f'task_{i}': {'completed': i % 2 == 0} for i in range(10000)
    },
    'actualTimes': {
        f'task_{i}': {'actual': 1.5} for i in range(10000)
    }
}
project_data = {
    'tasks': tasks,
    'time_tracking': time_tracking,
    'deadline': '2025-12-31T23:59:59Z'
}

def measure_completed_tasks_list():
    completed_tasks = len([
        task for task in tasks
        if time_tracking.get('taskTimers', {}).get(task.get('id', ''), {}).get('completed', False)
    ])
    return completed_tasks

def measure_completed_tasks_sum():
    completed_tasks = sum(
        1 for task in tasks
        if time_tracking.get('taskTimers', {}).get(task.get('id', ''), {}).get('completed', False)
    )
    return completed_tasks

if __name__ == '__main__':
    # Verify correctness
    assert measure_completed_tasks_list() == measure_completed_tasks_sum(), "Implementations do not match"

    # Warmup
    for _ in range(100):
        measure_completed_tasks_list()
        measure_completed_tasks_sum()

    start_time = time.time()
    for _ in range(1000):
        measure_completed_tasks_list()
    end_time_list = time.time() - start_time

    start_time = time.time()
    for _ in range(1000):
        measure_completed_tasks_sum()
    end_time_sum = time.time() - start_time

    print(f"Time taken for list comprehension (baseline): {end_time_list:.4f} seconds")
    print(f"Time taken for sum generator (optimized): {end_time_sum:.4f} seconds")
    if end_time_list > 0:
        improvement = (end_time_list - end_time_sum) / end_time_list * 100
        print(f"Improvement: {improvement:.2f}%")
