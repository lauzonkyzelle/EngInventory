# EngInventory

**School of Engineering Equipment & Tools Dispensing Inventory System**

An offline Windows desktop application for recording laboratory equipment, lending it to
students and faculty, keeping a fair waiting line when stock runs out, and spotting overdue
loans at a glance. Built with Python, PySide6 (Qt) and SQLite. Every core data structure and
algorithm is written from scratch in [`src/dsa/`](src/dsa/) (no `dict`, `heapq`, `deque`,
`bisect` or `sorted()` in the core logic).

![EngInventory main window](docs/screenshots/03_main_browse.png)

## Features

| | |
|---|---|
| **Equipment records** | Add items with specifications and a photo (JPG/PNG, 2 MB max); thumbnails are made automatically |
| **Search and browse** | Live search by Item ID or name prefix, category filter, A-Z or by-category listing |
| **Borrow and waitlist** | Borrow when stock is available; otherwise join a first-come, first-served waitlist |
| **Return and undo** | Return as Good, Damaged or Lost; the next person in line is assigned the item; `Ctrl+Z` undoes the last return |
| **Overdue alerts** | Overdue loans listed most overdue first |
| **Reports** | Export the inventory and the borrowing history to CSV |
| **Roles** | Administrator, Student and Faculty accounts with salted PBKDF2 password hashes |
| **Backup and restore** | One-file backup (database and photos); restore is checked before any data is replaced |
| **Works offline** | No network access anywhere; one running copy at a time |

## Quick start

### Use the installed app (Windows 10/11, 64-bit)

1. Run `EngInventory_Setup_1.0.0.exe`.
2. If Windows shows **"Windows protected your PC"**, choose **More info**, then **Run anyway**
   (the installer is not code-signed).
3. Allow the administrator prompt, finish the wizard, and launch **EngInventory**.

No Python or internet connection is needed. See the [user manual](docs/User_Manual.md).

### Run from source

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.main
```

Python 3.11 or 3.12 is recommended. On first launch the app creates its data folder and adds
8 sample items.

**Demo accounts** (change them under *File, Change Password* before real use):

| Role | Username | Password | ID number |
|---|---|---|---|
| Administrator | `admin` | `Admin@123` | |
| Student | `student1` | `Student@123` | `2024-0001` |
| Faculty | `faculty1` | `Faculty@123` | `FAC-100` |

## Where the data lives

`%LOCALAPPDATA%\EngInventory\` (usually `C:\Users\<name>\AppData\Local\EngInventory\`)

| Item | Contents |
|---|---|
| `inventory.db` | SQLite database: items, loans, waitlists, accounts |
| `images\`, `thumbnails\` | Item photos and 96 by 96 thumbnails |
| `backups\` | Default place for backups |
| `logs\app.log` | Application and audit log (including search timings) |

Set the `ENGINVENTORY_HOME` environment variable to use a different data folder, for example
to keep a large test dataset apart from your real data.

## Data structures and algorithms

| # | File | Structure | Used for |
|---|---|---|---|
| D1 | `hash_table.py` | Hash table (chaining) | Item by ID, serial index, waitlists |
| D2 | `avl_tree.py` | AVL tree | A-Z browse, range queries |
| D3 | `trie.py` | Trie | Live name-prefix search |
| D4 | `queue_fifo.py` | Queue | First-come, first-served waitlist |
| D5 | `stack.py` | Stack | Undo the last return |
| D6 | `min_heap.py` | Min-heap | Most overdue loans first |
| D7 | `linked_list.py` | Linked list | Active loan records |
| D8 | `sorting.py` | Merge sort (stable) | Category browse and report sorting |
| D9 | `binary_search.py` | Binary search | Item lookup in sorted records |

Each file starts with its complexity table. The full per-operation tables, the reasoning and
the measurements are in the [technical report](C:\Users\kyzelle\EngInventory\docs\Technical Report.pdf) and the
[complexity tables](/docs/Complexity%20Table.pdf).

## Architecture

![Architecture](/docs/Technical%20Report.pdf)

SQLite is the source of truth and gives durability; the in-memory structures give speed.
Every change is saved to SQLite in one transaction first, then applied to memory, and all
structures are rebuilt from SQLite on start-up.

## Project layout

```text
src/
  dsa/        D1-D9 data structures and algorithms
  db/         schema.sql and the SQLite wrapper (WAL, synchronous=FULL)
  models/     Item, Loan, User, WaitEntry
  services/   inventory (borrow, waitlist, return, undo, overdue, reports),
              auth, image, backup, bootstrap
  ui/         PySide6 main window, dialogs, theme
assets/icons/ application icon and logo
build/        PyInstaller spec and Inno Setup script
tests/        unit, service and hardening tests
tools/        benchmark and test-data generator
docs/         report, complexity tables, user manual, test log, references, evidence
```

## Testing and benchmarks

```powershell
python -m unittest discover -s tests -t . -v          # 35 tests
python tools/benchmark.py 5000                         # linear vs binary vs hash vs trie
python tools/generate_test_data.py 5000                # load test items (close the app first)
python tools/generate_test_data.py --remove            # remove them again
```

The tests cover every data structure (normal, boundary and error cases), the borrowing,
waitlist, return, undo and overdue rules, authentication, image limits, and backup/restore
safety. Code follows PEP 8 (`pycodestyle --max-line-length=79 --max-doc-length=72 src tests`).
See [Tests & Logs](/docs/Test%20and%20Logs.pdf) for the results and the clean-VM evidence.

## Building the Windows installer

Run on Windows from the project root:

```powershell
pip install -r requirements.txt
pyinstaller build/EngInventory.spec --noconfirm        # -> dist\EngInventory\EngInventory.exe
ISCC build\installer.iss                               # -> dist_installer\EngInventory_Setup_1.0.0.exe
```

[Inno Setup](https://jrsoftware.org/isinfo.php) is required for the second step. Verify the
installer on a clean Windows VM with no Python installed, using the steps in
[`docs/CLEAN_VM_EVIDENCE.docx`](/docs/Clean-VM%20Installation.jpg).

## Documentation

| Document | What it is |
|---|---|
| [`TECHNICAL_REPORT.docx`](/docs/Technical%20Report.pdf) | Architecture, DSA mapping, algorithms, trade-offs, testing and deployment |
| [`COMPLEXITY_TABLES.docx`](/docs/Complexity%20Table.pdf) | Big-O table for every operation of D1 to D9 |
| [`USER_MANUAL.docx`](/docs/User%20Manual.md) | Install, add an item, borrow, return, backup, uninstall |
| [`TESTS_AND_LOGS.docx`](/docs/Test%20and%20Logs.pdf) | Test levels, benchmark, logs and clean-VM results |
| [`CLEAN_VM_EVIDENCE.docx`](/docs/Clean-VM%20Installation.jpg) | Step-by-step installation verification form |
| [`REFERENCES.docx`](/docs/References.pdf) | Sources, libraries and credits |
| [`CONTRIBUTION_MATRIX.md`](/docs/Contribution%20Matrix.pdf) | Who built what |
| [`VIDEO_SCRIPT.md`](/docs/Video%20Script.pdf) | Script for the 3 to 5 minute DSA guidelines video |

## Team

Group **NN**, TCPE 2-1

| Member | 
|---|
| Perfas, Micaella Rhaine 
| Lauzon, Kyzelle Eunice D. 
| Umali, Reniel 
| Gregorio, Trisha Kaye 

## Known limitations

- Item details cannot be edited after creation (items can be added, re-photographed and
  deleted); reports are CSV only.
- Undo history is kept in memory and cleared when the program closes.
- Each PC has its own private data; there is no sync between computers (use backup and restore).
- The installer is unsigned, so Windows shows a SmartScreen warning.

## Acknowledgements

Built with [PySide6](https://doc.qt.io/qtforpython-6/), [Pillow](https://pillow.readthedocs.io/),
[SQLite](https://www.sqlite.org/), [PyInstaller](https://pyinstaller.org/) and
[Inno Setup](https://jrsoftware.org/isinfo.php). Full credits are in
[`docs/REFERENCES.docx`](/docs/References.pdf). This is an academic project.
