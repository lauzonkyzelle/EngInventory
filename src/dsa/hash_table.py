"""D1 Hash Table (separate chaining) - item lookup by Item ID / serial number.

Complexity   | average | worst
insert       | O(1)*   | O(n)      (*amortised, table doubles when load > 0.75)
get          | O(1)    | O(n)
delete       | O(1)    | O(n)
contains     | O(1)    | O(n)
Space: O(n + capacity)

How it works, in short: the table is an array of buckets. A hash
function turns a key into a number, and that number picks the bucket
the key belongs in. If two keys land in the same bucket (a collision),
they simply share it as a small list (a chain). When the table gets too
full, it doubles its bucket count so the chains stay short.
"""
from typing import Any, List

# Grow the table when entries per bucket (the load factor) passes this.
_MAX_LOAD_FACTOR = 0.75


class HashTable:
    """Hash table that resolves collisions with chaining.

    Keys must be int or str. Each bucket is a list of [key, value]
    pairs.
    """

    def __init__(self, capacity: int = 16) -> None:
        """Create an empty table of `capacity` buckets. O(capacity)."""
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self._buckets: List[list] = [[] for _ in range(capacity)]
        self._size = 0

    @staticmethod
    def _hash(key: Any) -> int:
        """Turn an int or str key into a 32-bit number."""
        if isinstance(key, bool) or not isinstance(key, (int, str)):
            raise TypeError("HashTable keys must be int or str")
        if isinstance(key, int):
            # Multiply by a large odd constant to spread the bits out.
            return (key * 2654435761) & 0xFFFFFFFF
        # Strings use the classic djb2 hash: hash * 33 + character.
        hash_value = 5381
        for char in key:
            hash_value = ((hash_value << 5) + hash_value
                          + ord(char)) & 0xFFFFFFFF
        return hash_value

    def _index(self, key: Any) -> int:
        """Return the bucket number for a key."""
        return self._hash(key) % len(self._buckets)

    def _grow(self) -> None:
        """Double the bucket count and re-place every pair."""
        old_buckets = self._buckets
        self._buckets = [[] for _ in range(len(old_buckets) * 2)]
        for bucket in old_buckets:
            for pair in bucket:
                self._buckets[self._index(pair[0])].append(pair)

    def insert(self, key: Any, value: Any) -> None:
        """Insert a key, or update its value if present. O(1) avg."""
        bucket = self._buckets[self._index(key)]
        for pair in bucket:
            if pair[0] == key:  # key already exists: just update it
                pair[1] = value
                return
        bucket.append([key, value])
        self._size += 1
        if self._size > _MAX_LOAD_FACTOR * len(self._buckets):
            self._grow()

    def get(self, key: Any, default: Any = None) -> Any:
        """Return the value for key, or default if absent. O(1) avg."""
        for pair in self._buckets[self._index(key)]:
            if pair[0] == key:
                return pair[1]
        return default

    def contains(self, key: Any) -> bool:
        """Return True if the key is present. O(1) average."""
        for pair in self._buckets[self._index(key)]:
            if pair[0] == key:
                return True
        return False

    def delete(self, key: Any) -> bool:
        """Remove a key; return False if it was absent. O(1) avg."""
        bucket = self._buckets[self._index(key)]
        for position in range(len(bucket)):
            if bucket[position][0] == key:
                bucket.pop(position)
                self._size -= 1
                return True
        return False

    def items(self) -> List[tuple]:
        """Return all (key, value) pairs, unordered. O(n + capacity)."""
        result = []
        for bucket in self._buckets:
            for pair in bucket:
                result.append((pair[0], pair[1]))
        return result

    def keys(self) -> list:
        """Return all keys, unordered. O(n + capacity)."""
        return [pair[0] for pair in self.items()]

    def values(self) -> list:
        """Return all values, unordered. O(n + capacity)."""
        return [pair[1] for pair in self.items()]

    def __len__(self) -> int:
        """Number of stored keys. O(1)."""
        return self._size
