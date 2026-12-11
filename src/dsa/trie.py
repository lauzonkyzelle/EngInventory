"""D3 Trie - prefix autocomplete in the search box.

Complexity        | time           (m = word length)
insert            | O(m)
search_prefix     | O(m + size of matching subtree)
contains          | O(m)
remove            | O(m)
Space: O(total characters).
Children are stored in our own HashTable (D1).

How it works, in short: a trie stores words one letter at a time. Each
node is one letter, and the path from the root down to a node spells a
prefix. Words that share a start (like "oscilloscope" and "oscillator")
share the same path, so finding every word that starts with "osc" means
walking down "o", "s", "c" once and then collecting everything below.
"""
from typing import Any, List, Optional

from src.dsa.hash_table import HashTable
from src.dsa.sorting import merge_sort


class _TrieNode:
    """One letter in the trie."""

    def __init__(self) -> None:
        # Maps a single character to the child node for that letter.
        self.children = HashTable(4)
        # Values of the words that end at this node. If the list is
        # not empty, a whole word finishes here.
        self.values: List[Any] = []


class Trie:
    """Case-insensitive prefix tree mapping words to values.

    A word may have more than one value.
    """

    def __init__(self) -> None:
        """Create an empty trie. O(1)."""
        self._root = _TrieNode()

    def insert(self, word: str, value: Any) -> None:
        """Add a (word, value) pair. O(m).

        Raises ValueError if the word is empty or not a string.
        """
        if not isinstance(word, str) or word == "":
            raise ValueError("word must be a non-empty string")
        node = self._root
        for char in word.lower():
            next_node = node.children.get(char)
            if next_node is None:  # no branch for this letter yet
                next_node = _TrieNode()
                node.children.insert(char, next_node)
            node = next_node
        node.values.append(value)

    def _find(self, text: str) -> Optional[_TrieNode]:
        """Follow the letters of text; return the last node or None."""
        node: Optional[_TrieNode] = self._root
        for char in text.lower():
            node = node.children.get(char)
            if node is None:
                return None
        return node

    def search_prefix(self, prefix: str,
                      limit: Optional[int] = None) -> List[tuple]:
        """Return (word, value) pairs for words starting with prefix.

        Results are sorted alphabetically. If limit is given, only the
        first `limit` results are returned. O(m + subtree).
        """
        start = self._find(prefix)
        if start is None:
            return []
        found: List[tuple] = []
        # Walk the whole subtree below the prefix, remembering the
        # letters collected so far (an explicit stack, no recursion).
        stack = [(start, prefix.lower())]
        while stack:
            node, text = stack.pop()
            for value in node.values:
                found.append((text, value))
            for char, child in node.children.items():
                stack.append((child, text + char))
        found = merge_sort(found, key=lambda pair: pair[0])
        return found[:limit] if limit is not None else found

    def contains(self, word: str) -> bool:
        """Return True if word was inserted as a whole word. O(m)."""
        node = self._find(word) if word else None
        return bool(node and node.values)

    def remove(self, word: str, value: Any = None) -> bool:
        """Remove a word's value and prune empty branches. O(m).

        If value is None, every value stored for the word is removed.
        Returns False if the word or value is not in the trie.
        """
        if not word:
            return False
        # Walk down, remembering each (parent, letter) step so we can
        # walk back up afterwards.
        path = []
        node = self._root
        for char in word.lower():
            next_node = node.children.get(char)
            if next_node is None:
                return False
            path.append((node, char))
            node = next_node
        if not node.values:  # the path exists but no word ends here
            return False
        if value is None:
            node.values = []
        elif value in node.values:
            node.values.remove(value)
        else:
            return False
        # Walk back up, deleting nodes that no longer lead to any
        # word. Stop at the first node that is still needed.
        for step in range(len(path) - 1, -1, -1):
            parent, char = path[step]
            child = parent.children.get(char)
            if len(child.values) == 0 and len(child.children) == 0:
                parent.children.delete(char)
            else:
                break
        return True
btree)
contains          | O(m)
remove            | O(m)
Space: O(total characters).
Children are stored in our own HashTable (D1).

How it works, in short: a trie stores words one letter at a time. Each
node is one letter, and the path from the root down to a node spells a
prefix. Words that share a start (like "oscilloscope" and "oscillator")
share the same path, so finding every word that starts with "osc" means
walking down "o", "s", "c" once and then collecting everything below.
"""
from typing import Any, List, Optional

from src.dsa.hash_table import HashTable
from src.dsa.sorting import merge_sort


class _TrieNode:
    """One letter in the trie."""

    def __init__(self) -> None:
        # Maps a single character to the child node for that letter.
        self.children = HashTable(4)
        # Values of the words that end at this node. If the list is
        # not empty, a whole word finishes here.
        self.values: List[Any] = []


class Trie:
    """Case-insensitive prefix tree mapping words to values.

    A word may have more than one value.
    """

    def __init__(self) -> None:
        """Create an empty trie. O(1)."""
        self._root = _TrieNode()

    def insert(self, word: str, value: Any) -> None:
        """Add a (word, value) pair. O(m).

        Raises ValueError if the word is empty or not a string.
        """
        if not isinstance(word, str) or word == "":
            raise ValueError("word must be a non-empty string")
        node = self._root
        for char in word.lower():
            next_node = node.children.get(char)
            if next_node is None:  # no branch for this letter yet
                next_node = _TrieNode()
                node.children.insert(char, next_node)
            node = next_node
        node.values.append(value)

    def _find(self, text: str) -> Optional[_TrieNode]:
        """Follow the letters of text; return the last node or None."""
        node: Optional[_TrieNode] = self._root
        for char in text.lower():
            node = node.children.get(char)
            if node is None:
                return None
        return node

    def search_prefix(self, prefix: str,
                      limit: Optional[int] = None) -> List[tuple]:
        """Return (word, value) pairs for words starting with prefix.

        Results are sorted alphabetically. If limit is given, only the
        first `limit` results are returned. O(m + subtree).
        """
        start = self._find(prefix)
        if start is None:
            return []
        found: List[tuple] = []
        # Walk the whole subtree below the prefix, remembering the
        # letters collected so far (an explicit stack, no recursion).
        stack = [(start, prefix.lower())]
        while stack:
            node, text = stack.pop()
            for value in node.values:
                found.append((text, value))
            for char, child in node.children.items():
                stack.append((child, text + char))
        found = merge_sort(found, key=lambda pair: pair[0])
        return found[:limit] if limit is not None else found

    def contains(self, word: str) -> bool:
        """Return True if word was inserted as a whole word. O(m)."""
        node = self._find(word) if word else None
        return bool(node and node.values)

    def remove(self, word: str, value: Any = None) -> bool:
        """Remove a word's value and prune empty branches. O(m).

        If value is None, every value stored for the word is removed.
        Returns False if the word or value is not in the trie.
        """
        if not word:
            return False
        # Walk down, remembering each (parent, letter) step so we can
        # walk back up afterwards.
        path = []
        node = self._root
        for char in word.lower():
            next_node = node.children.get(char)
            if next_node is None:
                return False
            path.append((node, char))
            node = next_node
        if not node.values:  # the path exists but no word ends here
            return False
        if value is None:
            node.values = []
        elif value in node.values:
            node.values.remove(value)
        else:
            return False
        # Walk back up, deleting nodes that no longer lead to any
        # word. Stop at the first node that is still needed.
        for step in range(len(path) - 1, -1, -1):
            parent, char = path[step]
            child = parent.children.get(char)
            if len(child.values) == 0 and len(child.children) == 0:
                parent.children.delete(char)
            else:
                break
        return True
