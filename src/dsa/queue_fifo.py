"""D4 Queue (linked, FIFO) - waitlist per item.

Complexity | time
enqueue    | O(1)
dequeue    | O(1)
front      | O(1)
is_empty   | O(1)
to_list    | O(n)
Space: O(n)
A queue is "first in, first out": the person who joined the waitlist
first is the first one served, like a line at a counter. It is built
from linked nodes with a pointer to the head (front of the line) and
the tail (back of the line), so joining at the back and leaving from
the front are both O(1) and never need to shift other elements.
"""
from typing import Any, List, Optional


class _QNode:
    """One link in the queue: a value and a pointer to the next node."""

    def __init__(self, value: Any) -> None:
        self.value = value
        self.next: Optional["_QNode"] = None


class Queue:
    """First-in first-out queue built on singly linked nodes."""

    def __init__(self) -> None:
        """Create an empty queue. O(1)."""
        self._head: Optional[_QNode] = None  # front of the line
        self._tail: Optional[_QNode] = None  # back of the line
        self._size = 0

    def enqueue(self, value: Any) -> None:
        """Add value at the back of the queue. O(1)."""
        node = _QNode(value)
        if self._tail:
            self._tail.next = node
        else:  # queue was empty, so the new node is also the head
            self._head = node
        self._tail = node
        self._size += 1

    def dequeue(self) -> Any:
        """Remove and return the front value. O(1).

        Raises IndexError if the queue is empty.
        """
        if self._head is None:
            raise IndexError("dequeue from empty queue")
        node = self._head
        self._head = node.next
        if self._head is None:  # the queue is now empty
            self._tail = None
        self._size -= 1
        return node.value

    def front(self) -> Any:
        """Return the front value without removing it. O(1).

        Raises IndexError if the queue is empty.
        """
        if self._head is None:
            raise IndexError("front of empty queue")
        return self._head.value

    def is_empty(self) -> bool:
        """Return True if the queue has no elements. O(1)."""
        return self._size == 0

    def to_list(self) -> List[Any]:
        """Return a snapshot of the values, front to back. O(n)."""
        result: List[Any] = []
        node = self._head
        while node:
            result.append(node.value)
            node = node.next
        return result

    def __len__(self) -> int:
        """Number of queued elements. O(1)."""
        return self._size
