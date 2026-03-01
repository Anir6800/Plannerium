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

def benchmark_current():
    calculate_time_statistics(project_data)

if __name__ == '__main__':
    # Warmup
    for _ in range(10):
        benchmark_current()

    start_time = time.time()
    for _ in range(100):
        benchmark_current()
    end_time = time.time()

    print(f"Time taken: {end_time - start_time:.4f} seconds")
