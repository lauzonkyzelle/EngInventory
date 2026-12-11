# EngInventory — Technical Report
School of Engineering Equipment & Tools Dispensing Inventory System
Group __ · Course __ · Section __ · Members: __________

## 1. Introduction
EngInventory is an offline Windows desktop application (Python 3.11, PySide6, SQLite) that lets students and faculty borrow, reserve and return laboratory equipment. All nine required data structures/algorithms (D1–D9) are implemented from scratch in `src/dsa/`; built-in containers are used only as backing arrays.

## 2. Architecture
```
 UI layer        src/ui/            PySide6 windows + dialogs (no business logic)
   |
 Service layer   src/services/      inventory_service, auth, image_service, backup_service, bootstrap
   |                  |
 DSA layer       src/dsa/           HashTable, AVLTree, Trie, Queue, Stack, MinHeap, LinkedList, merge_sort, binary_search
   |
 Persistence     src/db/            SQLite (schema.sql, write-through, WAL, synchronous=FULL)
 Files           %LOCALAPPDATA%\EngInventory\  images\ thumbnails\ backups\ logs\app.log
```
**Persistence strategy (Guideline 4).** SQLite provides durability; the in-memory structures provide query speed. Every mutation is committed to SQLite immediately (write-through) and the structures are rebuilt from SQLite on start (`InventoryService.reload`, 0.22 s for 5,000 items).

## 3. DSA mapping and complexity
| # | Structure | Serves | Operation → time | Why chosen over alternatives |
|---|-----------|--------|------------------|------------------------------|
| D1 | Hash table (chaining, load 0.75, doubling) | Item by ID; serial-number index (duplicate rejection); per-item waitlists; trie child maps; thumbnail cache | insert/get/delete/contains O(1) avg, O(n) worst | Exact lookups; a list scan is O(n), a BST O(log n) |
| D2 | AVL tree | A–Z browse; name range queries | insert/delete/search O(log n); in-order O(n); range O(log n + k) | Ordered output (hash cannot); height guaranteed ≤ 1.44 log n vs plain BST worst case O(n) |
| D3 | Trie | Live prefix search / autocomplete | insert/remove O(m); prefix O(m + k log k) | Cost depends on prefix length, not item count |
| D4 | Queue (linked) | FIFO waitlist per item | enqueue/dequeue/front O(1) | Fairness; array-queue dequeue would be O(n) |
| D5 | Stack | Undo last return | push/pop/peek O(1) | LIFO = “most recent first” |
| D6 | Min-heap | Overdue list, earliest due date first | heapify O(n); extract_min O(log n); peek O(1) | Most-urgent-first without fully sorting on every change |
| D7 | Singly linked list (head+tail) | Active loan records | insert O(1); remove/find O(n) | Frequent insert/remove on a small working set |
| D8 | Merge sort (stable) | Report exports; category browse | O(n log n), O(n) space | Stability keeps A–Z order inside equal categories |
| D9 | Binary search | Item-name lookup in the sorted inventory during history export | O(log n) | Fast lookup in a sorted array |

## 4. Algorithms
**Borrow.** Validate input and role → hash lookup of item O(1) → if `available > 0`: create loan (SQLite + linked list), `available -= 1`; else enqueue in the item’s FIFO queue (duplicate waiters rejected) and persist the wait entry.
**Return.** Find loan (O(L)) → remove from linked list → restore availability (or reduce quantity if Lost) → promote the queue head if a unit is free → push a `ReturnRecord` on the undo stack.
**Overdue detection.** Collect active loans with `due_date < today` → `heapify` O(n) → repeatedly `extract_min` → most overdue first.
**Undo.** Peek the stack, verify the state still allows reversal, then pop and reverse availability, quantity, condition, any promotion and the waitlist.

## 5. Trade-offs
- Hash tables are O(1) but unordered → paired with the AVL tree for sorted listings.
- AVL trees are O(log n) only if balanced → rotations after every insert/delete (`is_balanced()` is unit-tested; height is 14 for 5,000 items).
- Queues are fair but not searchable → duplicate-waiter check is O(w).
- The trie trades memory (one hash table per node) for prefix speed. **Measured:** for very broad prefixes (hundreds of hits) a naive scan is comparable (~0.8×) because the trie must collect and sort all k hits; for specific prefixes the trie is ~20–40× faster.
- The UI draws at most 200 rows per refresh (`MAX_ROWS`); drawing thousands of Qt table items per keystroke would exceed the 100 ms budget regardless of the data structure.
- The undo stack is memory-only: undo history does not survive a restart.

## 6. Security
PBKDF2-HMAC-SHA256, 200,000 iterations, 16-byte random salt per user, constant-time compare. ID numbers are unique per account so a borrower cannot register under someone else’s ID. Users can change their password (File → Change Password). The seeded demo admin password must be changed before real use. Restore validates the archive, extracts to a staging folder, runs `PRAGMA integrity_check` and only then swaps data in, so a bad backup cannot destroy live data.

## 7. Testing and measured performance
`python -m unittest discover -s tests -t . -v` → **28 tests, all passing** (DSA edge/error cases, borrow→waitlist→return→undo, overdue ordering, reports, backup/restore safety, auth rules, image rules, indexes).

Measured with `tools/benchmark.py 5000` (typical laptop; re-run on the demo machine and paste your numbers):
| Operation (5,000 items) | Time |
|---|---|
| Linear scan by ID | ≈ 0.07 ms (pure scan) / ≈ 0.4 ms (naive per-record work) |
| Binary search | ≈ 0.002 ms |
| Hash lookup | ≈ 0.0004 ms |
| Trie prefix “oscilloscope 77” | ≈ 0.01 ms |
| Trie prefix “oscil” (625 hits) | ≈ 1.3 ms |
| Build hash+trie+AVL | ≈ 100 ms |
| Startup reload (service) | ≈ 0.22 s |
| Requirement: search < 100 ms | PASS |

The status bar shows live “search / draw” timings, and every search is logged to `app.log` with `time_ms` and `render_ms` for Guideline 5 evidence.

## 8. Deployment
PyInstaller folder mode → Inno Setup (`build/installer.iss`, 64-bit mode so `{autopf}` = `C:\Program Files`). Runtime data lives only under `%LOCALAPPDATA%\EngInventory\`. First launch creates the folders, runs `schema.sql` and seeds 8 sample items. Unsigned installers trigger SmartScreen (“Windows protected your PC” → More info → Run anyway); production deployment would require code signing.

## 9. Limitations and future work
Edit-item form; PDF reports; barcode/QR input; statistics dashboard; persistent undo history; per-borrower loan limits.

## 10. References
List external tutorials/images used here (none are required by the code).
