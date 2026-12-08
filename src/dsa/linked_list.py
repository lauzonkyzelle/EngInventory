"""D7 Singly Linked List - active loans record store.

Complexity | time
insert     | O(1)   (at tail, tail pointer kept)
remove     | O(n)
traverse   | O(n)
Space: O(n)

A linked list is a chain of nodes. Each node holds one value and a
pointer to the next node. We keep a pointer to the head (first node)
and the tail (last node), so adding a new loan at the end does not
need a walk through the whole chain.
"""
from typing import Any, Callable, Iterator, Optional

class _LNode:
    """One link in the chain: a value and a pointer to the next node."""
    def __init__(self, value: Any) -> None:
        self.value = value
        self.next: Optional["_LNode"] = None

class LinkedList:
    """Singly linked list with head and tail pointers."""

    def __init__(self) -> None:
        """Create an empty list. O(1)."""
        self._head: Optional[_LNode] = None
        self._tail: Optional[_LNode] = None
        self._size = 0

    def insert(self, value: Any) -> None:
        """Append value at the tail. O(1)."""
        node = _LNode(value)
        if self._tail:
            self._tail.next = node
        else:  # list was empty, so the new node is also the head
            self._head = node
        self._tail = node
        self._size += 1

    def remove(self, predicate: Callable[[Any], bool]) -> Any:
        """Remove the first value the predicate accepts and return it.

        Returns None if nothing matches. O(n).
        """
        previous, current = None, self._head
        while current:
            if predicate(current.value):
                # Unlink the node by skipping over it.
                if previous:
                    previous.next = current.next
                else:  # we removed the head
                    self._head = current.next
                if current is self._tail:  # we removed the tail
                    self._tail = previous
                self._size -= 1
                return current.value
            previous, current = current, current.next
        return None
    
    def find(self, predicate: Callable[[Any], bool]) -> Any:
        """Return the first match of the predicate, or None. O(n)."""
        for value in self.traverse():
            if predicate(value):
                return value
        return None
    
    def traverse(self) -> Iterator[Any]:
        """Yield every value from head to tail. O(n)."""
        current = self._head
        while current:
            yield current.value
            current = current.next

    def __len__(self) -> int:
        """Number of nodes in the list. O(1)."""
        return self._size
