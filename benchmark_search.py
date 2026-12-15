
"""Benchmark exact Item ID lookup using three algorithms."""

import statistics
import time

from src.dsa.hash_table import HashTable
from src.dsa.binary_search import binary_search


def linear_search(items, target):
    """Find an item using a linear scan. O(n)."""
    for item in items:
        if item == target:
            return item
    return None


def measure(label, function, repetitions=1000):
    """Measure lookup time and report the median in milliseconds."""
    for _ in range(10):
        function()

    timings = []

    for _ in range(repetitions):
        start = time.perf_counter()
        function()
        elapsed = time.perf_counter() - start
        timings.append(elapsed * 1000)

    median = statistics.median(timings)
    average = statistics.mean(timings)

    print(f"{label}:")
    print(f"  Median:  {median:.6f} ms")
    print(f"  Average: {average:.6f} ms")


def main():
    """Build the dataset and benchmark the three lookup methods."""
    items = list(range(1, 5001))
    target = 5000

    hash_table = HashTable()

    for item in items:
        hash_table.insert(item, item)

    print("Dataset size:", len(items))
    print("Target ID:", target)
    print()

    measure(
        "Linear Search",
        lambda: linear_search(items, target)
    )

    measure(
        "Binary Search",
        lambda: binary_search(items, target)
    )

    measure(
        "Hash Table Lookup",
        lambda: hash_table.get(target)
    )


if __name__ == "__main__":
    main()
