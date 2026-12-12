"""D2 AVL Tree (self-balancing binary search tree).

Used for: the sorted browse listing and name range queries.

Complexity     | time
insert         | O(log n)
delete         | O(log n)
search         | O(log n)
in_order       | O(n)
range_query    | O(log n + k)   (k = number of results)
rotations      | O(1)
Space: O(n)

How it works, in short: it's a normal binary search tree, but after every
insert/delete we look at each node on the way back up. If one side of a node
is more than 1 taller than the other, we rotate to even it out.
That keeps the height around log n, so every operation stays fast.
"""
from typing import Any, List, Optional

"""D2 AVL Tree (self-balancing binary search tree).

Used for: the sorted browse listing and name range queries.

Complexity     | time
insert         | O(log n)
delete         | O(log n)
search         | O(log n)
in_order       | O(n)
range_query    | O(log n + k)   (k = number of results)
rotations      | O(1)
Space: O(n)

How it works, in short: it is a normal binary search tree, but after
every insert or delete we check each node on the way back up. If one
side of a node is more than 1 level taller than the other, we rotate
to even it out. That keeps the height near log n, so every operation
stays fast.
"""
from typing import Any, List, Optional


class _Node:
    """One tree node: a key, its value, two children and its height."""

    def __init__(self, key: Any, value: Any) -> None:
        self.key = key
        self.value = value
        self.left: Optional["_Node"] = None
        self.right: Optional["_Node"] = None
        self.height = 1  # a lone node has height 1


def _height(node: Optional[_Node]) -> int:
    """Height of a node; an empty spot (None) counts as 0."""
    return node.height if node else 0


def _refresh_height(node: _Node) -> None:
    """Recompute a node's height from its children.

    Call this after changing a node's children.
    """
    left_height = _height(node.left)
    right_height = _height(node.right)
    node.height = 1 + max(left_height, right_height)


def _balance_factor(node: Optional[_Node]) -> int:
    """Return left height minus right height.

    Anything outside -1..1 means the node is unbalanced.
    """
    if node is None:
        return 0
    return _height(node.left) - _height(node.right)


def rotate_right(y: _Node) -> _Node:
    """Right rotation: y's left child becomes the new top. O(1).

           y              x
          / \\            / \\
         x   C   -->    A   y
        / \\                / \\
       A   B              B   C
    """
    x = y.left
    y.left = x.right  # B moves over to y
    x.right = y
    _refresh_height(y)  # y is lower now, so fix it first
    _refresh_height(x)
    return x


def rotate_left(x: _Node) -> _Node:
    """Left rotation: x's right child becomes the new top. O(1).

    This is the mirror image of rotate_right.
    """
    y = x.right
    x.right = y.left
    y.left = x
    _refresh_height(x)
    _refresh_height(y)
    return y


def _rebalance(node: _Node) -> _Node:
    """Fix this node if it is lopsided.

    Returns the new top of the subtree.
    """
    _refresh_height(node)
    balance = _balance_factor(node)

    if balance > 1:  # too heavy on the left
        if _balance_factor(node.left) < 0:
            # Left-right case: straighten the left child first.
            node.left = rotate_left(node.left)
        return rotate_right(node)

    if balance < -1:  # too heavy on the right
        if _balance_factor(node.right) > 0:
            # Right-left case: straighten the right child first.
            node.right = rotate_right(node.right)
        return rotate_left(node)

    return node  # already fine


class AVLTree:
    """Ordered map. Keys must support < and == (tuples work well)."""

    def __init__(self) -> None:
        """Create an empty tree. O(1)."""
        self._root: Optional[_Node] = None
        self._size = 0

    # ---------------------------------------------------------- insert
    def insert(self, key: Any, value: Any) -> None:
        """Add a key, or replace its value if it exists. O(log n)."""
        self._root = self._insert(self._root, key, value)

    def _insert(self, node: Optional[_Node], key: Any,
                value: Any) -> _Node:
        if node is None:  # found the empty spot
            self._size += 1
            return _Node(key, value)

        if key < node.key:
            node.left = self._insert(node.left, key, value)
        elif node.key < key:
            node.right = self._insert(node.right, key, value)
        else:  # same key: just update the value
            node.value = value
            return node

        return _rebalance(node)

    # ---------------------------------------------------------- delete
    def delete(self, key: Any) -> bool:
        """Remove a key. Returns False if it was not there. O(log n)."""
        size_before = self._size
        self._root = self._delete(self._root, key)
        return self._size < size_before

    def _delete(self, node: Optional[_Node],
                key: Any) -> Optional[_Node]:
        if node is None:  # key not in the tree
            return None

        if key < node.key:
            node.left = self._delete(node.left, key)
        elif node.key < key:
            node.right = self._delete(node.right, key)
        else:
            # Found it. With 0 or 1 child, replace the node by its
            # child.
            if node.left is None or node.right is None:
                self._size -= 1
                return node.left if node.left else node.right
            # With 2 children: copy in the next-larger key (the
            # leftmost node of the right side), then delete that
            # copy from the right side.
            successor = node.right
            while successor.left:
                successor = successor.left
            node.key, node.value = successor.key, successor.value
            node.right = self._delete(node.right, successor.key)

        return _rebalance(node)

    # ---------------------------------------------------------- lookups
    def search(self, key: Any, default: Any = None) -> Any:
        """Return the value for key, or default if missing. O(log n)."""
        node = self._root
        while node:
            if key < node.key:
                node = node.left
            elif node.key < key:
                node = node.right
            else:
                return node.value
        return default

    def in_order_traversal(self) -> List[tuple]:
        """Return all (key, value) pairs in sorted order. O(n).

        Uses our own stack instead of recursion, so a big tree
        cannot hit Python's recursion limit.
        """
        result: List[tuple] = []
        pending: List[_Node] = []
        node = self._root
        while pending or node:
            while node:  # go as far left as possible
                pending.append(node)
                node = node.left
            node = pending.pop()
            result.append((node.key, node.value))
            node = node.right
        return result

    def range_query(self, low: Any, high: Any) -> List[tuple]:
        """Return pairs with low <= key <= high, sorted.

        Time: O(log n + k).
        """
        result: List[tuple] = []
        self._collect_range(self._root, low, high, result)
        return result

    def _collect_range(self, node: Optional[_Node], low: Any,
                       high: Any, result: list) -> None:
        if node is None:
            return
        if low < node.key:  # smaller keys may still be in range
            self._collect_range(node.left, low, high, result)
        if not (node.key < low) and not (high < node.key):
            result.append((node.key, node.value))
        if node.key < high:  # larger keys may still be in range
            self._collect_range(node.right, low, high, result)

    # ---------------------------------------------------------- info
    def height(self) -> int:
        """Height of the whole tree (0 if empty). O(1)."""
        return _height(self._root)

    def is_balanced(self) -> bool:
        """Check the AVL rule holds everywhere. O(n).

        Used by the tests.
        """
        def check(node: Optional[_Node]) -> bool:
            if node is None:
                return True
            return (-1 <= _balance_factor(node) <= 1
                    and check(node.left) and check(node.right))
        return check(self._root)

    def __len__(self) -> int:
        """Number of keys stored. O(1)."""
        return self._size

class _Node:
    def __init__(self, key: Any, value: Any) -> None:
        self.key = key
        self.value = value
        self.left: Optional["_Node"] = None
        self.right: Optional["_Node"] = None
        self.height = 1           # a lone node has height 1

def _height(node: Optional[_Node]) -> int:
    return node.height if node else 0


def _refresh_height(node: _Node) -> None:
    left_h = _height(node.left)
    right_h = _height(node.right)
    node.height = 1 + (left_h if left_h > right_h else right_h)


def _balance_factor(node: Optional[_Node]) -> int:
    if node is None:
        return 0
    return _height(node.left) - _height(node.right)


def rotate_right(y: _Node) -> _Node:
    x = y.left
    y.left = x.right   # B moves over to y
    x.right = y
    _refresh_height(y) 
    _refresh_height(x)
    return x


def rotate_left(x:_Node) -> _Node:
    y = x.right
    x.right = y.left
    y.left = x
    _refresh_height(x)
    _refresh_height(y)
    return y


def _rebalance(node: _Node) -> _Node:
    _refresh_height(node)
    balance = _balance_factor(node)
    if balance > 1:
        if _balance_factor(node.left) < 0:
            node.left = rotate_left(node.left)
        return rotate_right(node)
    if balance < -1:
        if _balance_factor(node.right) > 0:
            node.right = rotate_right(node.right)
            return rotate_left(node)
        return node


class AVLTree:
    """Ordered map. Keys must support < and == (tuples work well)."""
    
    def __init__(self) -> None:
        """Create and empty tree. 0(1)."""
        self._root: Optional[_Node] = None
        self.size = 0
    def insert(self, key: Any, value: Any) -> None:
        self._root = self._insert(self._root, key, value)
    def _insert(self, node: Optional[_Node], key: Any, value: Any) -> _Node:
        if node is None:
            self._size += 1
            return _Node(key, value)
        if key < node.key:
            node.left = self._insert(node.left, key, value)
        elif node.key < key:
            node.right = self._insert(node.right, key, value)
        else:
            node.value = value
            return node
        return _rebalance(node)


def _delete(self, node: Optional[_Node], key: Any) -> Optional[_Node]:
        if node is None:                 
            return None
        if key < node.key:
            node.left = self._delete(node.left, key)
        elif node.key < key:
            node.right = self._delete(node.right, key)
        else:
            if node.left is None or node.right is None:
                self._size -= 1
                return node.left if node.left else node.right
            successor = node.right
            while successor.left:
                successor = successor.left
            node.key, node.value = successor.key, successor.value
            node.right = self._delete(node.right, successor.key)
        return _rebalance(node)


def search(self, key: Any, default: Any = None) -> Any:
        """Return the value for key, or default if missing. O(log n)."""
        node = self._root
        while node:
            if key < node.key:
                node = node.left
            elif node.key < key:
                node = node.right
            else:
                return node.value
        return default


def in_order_traversal(self) -> List[tuple]:
        result: List[tuple] = []
        pending: List[_Node] = []
        node = self._root
        while pending or node:
            while node:                  # go as far left as possible
                pending.append(node)
                node = node.left
            node = pending.pop()
            result.append((node.key, node.value))
            node = node.right
        return result


def range_query(self, low: Any, high: Any) -> List[tuple]:
        """All pairs with low <= key <= high, in sorted order. O(log n + k)."""
        result: List[tuple] = []
        self._collect_range(self._root, low, high, result)
        return result


def _collect_range(self, node: Optional[_Node], low: Any, high: Any,
                       result: list) -> None:
        if node is None:
            return
        if low < node.key:               # smaller keys might still be in range
            self._collect_range(node.left, low, high, result)
        if not (node.key < low) and not (high < node.key):
            result.append((node.key, node.value))
        if node.key < high:              # larger keys might still be in range
            self._collect_range(node.right, low, high, result)


def height(self) -> int:
        """Height of the whole tree (0 if empty). O(1)."""
        return _height(self._root)


def is_balanced(self) -> bool:
        """Check the AVL rule holds everywhere (used by the tests). O(n)."""
        def check(node: Optional[_Node]) -> bool:
            if node is None:
                return True
            return (-1 <= _balance_factor(node) <= 1
                    and check(node.left) and check(node.right))
        return check(self._root)


def __len__(self) -> int:
        """Number of keys stored. O(1)."""
        return self._size
