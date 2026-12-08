"""D6 Min-Heap (array binary heap) - overdue dashboard, earliest due first.

Complexity   | time
insert       | O(log n)
extract_min  | O(log n)
peek_min     | O(1)
heapify      | O(n)
Space: O(n)

A heap is a binary tree stored in a plain array. For the item at index
i, its parent is at (i - 1) // 2 and its children are at 2 * i + 1 and
2 * i + 2. The rule is that a parent is never larger than its children,
so the smallest priority always sits at index 0.
"""
from typing import Any, List

class MinHeap:
    """Min-heap of (priority, payload); only priority is compared."""

    def __init__(self) -> None:
        """Create an empty heap. O(1)."""
        # Each entry is a two-item list: [priority, payload].
        self._items: List[list] = []

    def insert(self, priority: Any, payload: Any = None) -> None:
        """Add (priority, payload) and sift it up. O(log n)."""
        self._items.append([priority, payload])
        self._sift_up(len(self._items) - 1)

    def extract_min(self) -> tuple:
        """Remove and return the smallest (priority, payload). O(log n).

        Raises IndexError if the heap is empty.
        """
        if not self._items:
            raise IndexError("extract from empty heap")
        top = self._items[0]
        last = self._items.pop()
        if self._items:
            # Move the last entry to the root, then sink it into place.
            self._items[0] = last
            self._sift_down(0)
        return (top[0], top[1])

    def peek_min(self) -> tuple:
        """Return the smallest (priority, payload), keeping it. O(1).

        Raises IndexError if the heap is empty.
        """
        if not self._items:
            raise IndexError("peek at empty heap")
        return (self._items[0][0], self._items[0][1])

    def heapify(self, pairs: List[tuple]) -> None:
        """Build the heap from (priority, payload) pairs. O(n).

        Faster than n separate inserts: we sift down every parent
        node, starting from the last one and moving back to the root.
        """
        self._items = [[pair[0], pair[1]] for pair in pairs]
        for index in range(len(self._items) // 2 - 1, -1, -1):
            self._sift_down(index)

    def _sift_up(self, index: int) -> None:
        """Swap an entry upward while it is smaller than its parent."""
        items = self._items
        while index > 0:
            parent = (index - 1) // 2
            if items[index][0] < items[parent][0]:
                items[index], items[parent] = items[parent], items[index]
                index = parent
            else:
                break

    def _sift_down(self, index: int) -> None:
        """Swap an entry downward while a child is smaller than it."""
        items, size = self._items, len(self._items)
        while True:
            left = 2 * index + 1
            right = 2 * index + 2
            smallest = index
            if left < size and items[left][0] < items[smallest][0]:
                smallest = left
            if right < size and items[right][0] < items[smallest][0]:
                smallest = right
            if smallest == index:  # heap rule holds, so we are done
                return
            items[index], items[smallest] = items[smallest], items[index]
            index = smallest

    def is_empty(self) -> bool:
        """Return True if the heap has no elements. O(1)."""
        return len(self._items) == 0

    def __len__(self) -> int:
        """Number of elements in the heap. O(1)."""
        return len(self._items)