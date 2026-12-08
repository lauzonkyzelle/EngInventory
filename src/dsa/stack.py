"""D5 Stack (LIFO) - undo of last return action.

Complexity | time
push       | O(1) amortised
pop        | O(1)
peek       | O(1)
Space: O(n)

A stack is "last in, first out": the most recent item added is the
first one taken off, like a pile of plates. That is exactly what undo
needs, because the latest return is the first one we want to reverse.
"""
from typing import Any, List

class Stack:
    def __init__(self) -> None:
        """Create an empty stack. O(1)."""
        self._data: List[Any] = []

    def push(self, value: Any) -> None:
        """Put value on top of the stack. O(1) amortised."""
        self._data.append(value)

    def pop(self) -> Any:
        """Remove and return the top value. O(1).

        Raises IndexError if the stack is empty.
        """
        if not self._data:
            raise IndexError("pop from empty stack")
        return self._data.pop()

    def peek(self) -> Any:
        """Return the top value without removing it. O(1).

        Raises IndexError if the stack is empty.
        """
        if not self._data:
            raise IndexError("peek at empty stack")
        return self._data[-1]

    def is_empty(self) -> bool:
        """Return True if the stack has no elements. O(1)."""
        return len(self._data) == 0

    def __len__(self) -> int:
        """Number of elements in the stack. O(1)."""
        return len(self._data)