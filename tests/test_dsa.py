"""Unit tests for D1-D9 (normal, boundary and error cases)."""
import unittest

from src.dsa.avl_tree import AVLTree
from src.dsa.binary_search import binary_search
from src.dsa.hash_table import HashTable
from src.dsa.linked_list import LinkedList
from src.dsa.min_heap import MinHeap
from src.dsa.queue_fifo import Queue
from src.dsa.sorting import merge_sort
from src.dsa.stack import Stack
from src.dsa.trie import Trie


class TestHashTable(unittest.TestCase):
    def test_all(self):
        h = HashTable(2)
        for i in range(500):
            h.insert(i, i * 2)
        self.assertEqual(len(h), 500)
        self.assertEqual(h.get(250), 500)
        self.assertTrue(h.contains(499))
        self.assertIsNone(h.get(9999))
        h.insert(5, "x")
        self.assertEqual(h.get(5), "x")
        self.assertEqual(len(h), 500)
        self.assertTrue(h.delete(5))
        self.assertFalse(h.delete(5))
        self.assertFalse(h.contains(5))
        h.insert("SN-1", "a")
        self.assertEqual(h.get("SN-1"), "a")
        with self.assertRaises(TypeError):
            h.insert(1.5, 1)
        with self.assertRaises(ValueError):
            HashTable(0)


class TestAVL(unittest.TestCase):
    def test_sorted_and_balanced(self):
        t = AVLTree()
        for i in range(1, 1025):  # ascending = worst case for plain BST
            t.insert(i, str(i))
        self.assertEqual(len(t), 1024)
        self.assertTrue(t.is_balanced())
        self.assertLessEqual(t.height(), 11)
        keys = [k for k, _ in t.in_order_traversal()]
        self.assertEqual(keys, list(range(1, 1025)))
        self.assertEqual(t.search(500), "500")
        self.assertIsNone(t.search(0))

    def test_delete_range(self):
        t = AVLTree()
        for k in [50, 30, 70, 20, 40, 60, 80, 10]:
            t.insert(k, k)
        self.assertTrue(t.delete(30))
        self.assertTrue(t.delete(50))
        self.assertFalse(t.delete(999))
        self.assertEqual(len(t), 6)
        self.assertTrue(t.is_balanced())
        self.assertEqual([k for k, _ in t.range_query(15, 65)], [20, 40, 60])
        self.assertEqual(t.range_query(100, 200), [])
        t.insert(40, "new")
        self.assertEqual(t.search(40), "new")
        self.assertEqual(len(t), 6)

    def test_empty_tree(self):
        t = AVLTree()
        self.assertEqual(len(t), 0)
        self.assertEqual(t.height(), 0)
        self.assertTrue(t.is_balanced())
        self.assertIsNone(t.search(1))
        self.assertEqual(t.search(1, "missing"), "missing")
        self.assertFalse(t.delete(1))
        self.assertEqual(t.in_order_traversal(), [])
        self.assertEqual(t.range_query(0, 10), [])

    def test_delete_down_to_empty(self):
        t = AVLTree()
        for k in [5, 2, 8, 1, 9]:
            t.insert(k, k)
        for k in [5, 2, 8, 1, 9]:
            self.assertTrue(t.delete(k))
            self.assertTrue(t.is_balanced())
        self.assertEqual(len(t), 0)
        self.assertEqual(t.height(), 0)
        t.insert(3, "again")  # the tree is still usable
        self.assertEqual(t.search(3), "again")


class TestTrie(unittest.TestCase):
    def test_all(self):
        t = Trie()
        t.insert("Oscilloscope", 1)
        t.insert("Oscillator", 2)
        t.insert("Multimeter", 3)
        t.insert("multimeter", 4)
        self.assertEqual([v for _, v in t.search_prefix("osc")], [2, 1])
        self.assertEqual(len(t.search_prefix("MULTI")), 2)
        self.assertEqual(t.search_prefix("zzz"), [])
        self.assertEqual(len(t.search_prefix("o", limit=1)), 1)
        self.assertTrue(t.contains("oscillator"))
        self.assertTrue(t.remove("oscillator", 2))
        self.assertFalse(t.remove("oscillator", 2))
        self.assertFalse(t.contains("oscillator"))
        self.assertEqual([v for _, v in t.search_prefix("osc")], [1])
        self.assertTrue(t.remove("multimeter", 3))
        self.assertEqual([v for _, v in t.search_prefix("m")], [4])
        with self.assertRaises(ValueError):
            t.insert("", 1)


class TestQueue(unittest.TestCase):
    def test_all(self):
        q = Queue()
        self.assertTrue(q.is_empty())
        with self.assertRaises(IndexError):
            q.dequeue()
        with self.assertRaises(IndexError):
            q.front()
        for x in "abc":
            q.enqueue(x)
        self.assertEqual(q.front(), "a")
        self.assertEqual(q.dequeue(), "a")
        self.assertEqual(q.to_list(), ["b", "c"])
        q.dequeue()
        q.dequeue()
        self.assertTrue(q.is_empty())
        q.enqueue("z")
        self.assertEqual(len(q), 1)


class TestStack(unittest.TestCase):
    def test_all(self):
        s = Stack()
        self.assertTrue(s.is_empty())
        with self.assertRaises(IndexError):
            s.pop()
        with self.assertRaises(IndexError):
            s.peek()
        s.push(1)
        s.push(2)
        self.assertEqual(s.peek(), 2)
        self.assertEqual(s.pop(), 2)
        self.assertEqual(s.pop(), 1)
        self.assertEqual(len(s), 0)


class TestHeap(unittest.TestCase):
    def test_all(self):
        h = MinHeap()
        with self.assertRaises(IndexError):
            h.extract_min()
        for p in [5, 3, 8, 1, 9, 2]:
            h.insert(p, "p%d" % p)
        self.assertEqual(h.peek_min(), (1, "p1"))
        out = [h.extract_min()[0] for _ in range(6)]
        self.assertEqual(out, [1, 2, 3, 5, 8, 9])
        self.assertTrue(h.is_empty())
        h.heapify([(4, "d"), (2, "b"), (3, "c"), (1, "a")])
        self.assertEqual(h.extract_min(), (1, "a"))
        self.assertEqual(len(h), 3)
        h.heapify([])
        self.assertTrue(h.is_empty())

    def test_empty_and_single(self):
        h = MinHeap()
        self.assertTrue(h.is_empty())
        self.assertEqual(len(h), 0)
        with self.assertRaises(IndexError):
            h.peek_min()
        h.insert(7, "only")
        self.assertEqual(h.peek_min(), (7, "only"))
        self.assertEqual(h.extract_min(), (7, "only"))
        with self.assertRaises(IndexError):
            h.extract_min()

    def test_equal_priorities(self):
        h = MinHeap()
        for name in ["a", "b", "c"]:
            h.insert(1, name)
        self.assertEqual(len(h), 3)
        self.assertEqual(h.extract_min()[0], 1)
        self.assertEqual(h.extract_min()[0], 1)
        self.assertEqual(h.extract_min()[0], 1)
        self.assertTrue(h.is_empty())


class TestLinkedList(unittest.TestCase):
    def test_all(self):
        ll = LinkedList()
        for i in range(5):
            ll.insert(i)
        self.assertEqual(list(ll.traverse()), [0, 1, 2, 3, 4])
        self.assertEqual(ll.remove(lambda v: v == 0), 0)   # head
        self.assertEqual(ll.remove(lambda v: v == 4), 4)   # tail
        self.assertIsNone(ll.remove(lambda v: v == 99))
        ll.insert(7)                                       # tail pointer ok
        self.assertEqual(list(ll.traverse()), [1, 2, 3, 7])
        self.assertEqual(len(ll), 4)
        self.assertEqual(ll.find(lambda v: v > 2), 3)

    def test_empty_and_single(self):
        ll = LinkedList()
        self.assertEqual(len(ll), 0)
        self.assertEqual(list(ll.traverse()), [])
        self.assertIsNone(ll.find(lambda v: True))
        self.assertIsNone(ll.remove(lambda v: True))
        ll.insert("x")
        self.assertEqual(ll.remove(lambda v: v == "x"), "x")
        self.assertEqual(len(ll), 0)
        ll.insert("y")  # head and tail were reset correctly
        self.assertEqual(list(ll.traverse()), ["y"])
        self.assertEqual(len(ll), 1)


class TestSortAndSearch(unittest.TestCase):
    def test_merge_sort(self):
        self.assertEqual(merge_sort([]), [])
        self.assertEqual(merge_sort([3, 1, 2]), [1, 2, 3])
        self.assertEqual(merge_sort([3, 1, 2], reverse=True), [3, 2, 1])
        data = [("b", 1), ("a", 1), ("c", 0), ("d", 1)]
        self.assertEqual(merge_sort(data, key=lambda p: p[1]),
                         [("c", 0), ("b", 1), ("a", 1), ("d", 1)])  # stable
        self.assertEqual(merge_sort(data, key=lambda p: p[1], reverse=True),
                         [("b", 1), ("a", 1), ("d", 1), ("c", 0)])  # stable
        self.assertEqual(data[0], ("b", 1))  # input untouched

    def test_binary_search(self):
        a = [1, 3, 5, 7, 9, 11]
        self.assertEqual(binary_search(a, 1), 0)
        self.assertEqual(binary_search(a, 11), 5)
        self.assertEqual(binary_search(a, 7), 3)
        self.assertEqual(binary_search(a, 4), -1)
        self.assertEqual(binary_search([], 1), -1)
        pairs = [(1, "a"), (2, "b")]
        self.assertEqual(binary_search(pairs, 2, key=lambda p: p[0]), 1)

    def test_merge_sort_errors_and_boundaries(self):
        with self.assertRaises(TypeError):
            merge_sort([1, "a", 2])  # values cannot be compared
        single = [5]
        result = merge_sort(single)
        self.assertEqual(result, [5])
        self.assertIsNot(result, single)  # always a new list
        self.assertEqual(merge_sort([2, 2, 2]), [2, 2, 2])
        self.assertEqual(merge_sort([1, 2, 3]), [1, 2, 3])  # sorted input

    def test_binary_search_boundaries(self):
        a = [10, 20, 30]
        self.assertEqual(binary_search(a, 5), -1)    # below the range
        self.assertEqual(binary_search(a, 99), -1)   # above the range
        self.assertEqual(binary_search([4], 4), 0)
        self.assertEqual(binary_search([4], 5), -1)
        self.assertEqual(binary_search(a, 30), 2)


if __name__ == "__main__":
    unittest.main()
