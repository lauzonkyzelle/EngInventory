"""Inventory business logic wired to the custom data structures.

Structure map (see docs/DSA_MAPPING.md):
  D1 HashTable   items by Item ID, serial-number index, per-item waitlists
  D2 AVLTree     name-sorted browse listing / range queries
  D3 Trie        prefix autocomplete over item names
  D4 Queue       FIFO waitlist per item
  D5 Stack       undo of the last return
  D6 MinHeap     overdue loans, earliest due date first
  D7 LinkedList  active loan records
  D8 merge_sort  report sorting          D9 binary_search  report item lookup
Every mutation is written through to SQLite immediately.
"""
import csv
import datetime
import logging
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple

from src.app_paths import Paths
from src.db.db_manager import Database
from src.dsa.avl_tree import AVLTree
from src.dsa.binary_search import binary_search
from src.dsa.hash_table import HashTable
from src.dsa.linked_list import LinkedList
from src.dsa.min_heap import MinHeap
from src.dsa.queue_fifo import Queue
from src.dsa.sorting import merge_sort
from src.dsa.stack import Stack
from src.dsa.trie import Trie
from src.services.image_service import ImageService
from src.models.models import (CONDITIONS, RETURN_CONDITIONS, ROLES, Item, Loan,
                                 User, ValidationError, WaitEntry)

log = logging.getLogger("inventory")
audit = logging.getLogger("audit")


@dataclass
class ReturnRecord:
    """Everything needed to reverse one return (pushed on the undo stack)."""

    loan: Loan
    d_avail: int
    d_qty: int
    prev_condition: str
    promoted_loan_id: Optional[int]
    promoted_wait_id: Optional[int]


def _parse_date(text: str, field: str) -> datetime.date:
    """Parse YYYY-MM-DD or raise ValidationError. O(1)."""
    try:
        return datetime.date.fromisoformat(text.strip())
    except ValueError:
        raise ValidationError("%s must be a valid date in YYYY-MM-DD format." % field)


class InventoryService:
    """Business logic over the custom DSA structures, written through to SQLite."""

    def __init__(self, db: Database, paths: Paths,
                 today_fn: Callable[[], datetime.date] = datetime.date.today) -> None:
        self.db, self.paths, self.images = db, paths, ImageService(paths)
        self.today_fn = today_fn
        self.notices: List[str] = []
        self.reload()

    def today(self) -> str:
        """Today as YYYY-MM-DD (injectable clock for tests). O(1)."""
        return self.today_fn().isoformat()

    # ------------------------------------------------------------ loading
    def reload(self) -> None:
        """Rebuild all in-memory structures from SQLite. O(n log n)."""
        self.items = HashTable()          # item_id -> Item
        self.serials = HashTable()        # serial (lower) -> item_id
        self.name_tree = AVLTree()        # (name_lower, item_id) -> Item
        self.name_trie = Trie()           # name -> item_id
        self.waitlists = HashTable()      # item_id -> Queue[WaitEntry]
        self.active_loans = LinkedList()  # Loan
        self.undo_stack = Stack()         # ReturnRecord
        for r in self.db.query("SELECT * FROM items"):
            self._index_item(Item(**{k: r[k] for k in r.keys()}))
        for r in self.db.query("SELECT * FROM loans WHERE status='active' ORDER BY loan_id"):
            self.active_loans.insert(Loan(**{k: r[k] for k in r.keys()}))
        for _, item in self.name_tree.in_order_traversal():
            self.waitlists.insert(item.item_id, self._load_queue(item.item_id))

    def _load_queue(self, item_id: int) -> Queue:
        """Rebuild one item's FIFO queue from SQLite. O(w)."""
        q = Queue()
        for r in self.db.query("SELECT * FROM waitlist WHERE item_id=? AND status='waiting' "
                               "ORDER BY wait_id", (item_id,)):
            q.enqueue(WaitEntry(**{k: r[k] for k in r.keys() if k != "status"}))
        return q

    def _index_item(self, it: Item) -> None:
        self.items.insert(it.item_id, it)
        self.serials.insert(it.serial_no.lower(), it.item_id)
        self.name_tree.insert((it.name.lower(), it.item_id), it)
        self.name_trie.insert(it.name, it.item_id)

    def _unindex_item(self, it: Item) -> None:
        self.items.delete(it.item_id)
        self.serials.delete(it.serial_no.lower())
        self.name_tree.delete((it.name.lower(), it.item_id))
        self.name_trie.remove(it.name, it.item_id)
        self.waitlists.delete(it.item_id)

    @staticmethod
    def _require_admin(user: User) -> None:
        if not user.is_admin:
            raise ValidationError("Administrator access is required for this action.")

    # ------------------------------------------------------- F1 / F2 items
    def add_item(self, user: User, name: str, category: str, manufacturer: str, model: str,
                 serial_no: str, quantity: str, condition: str, location: str,
                 date_acquired: str, image_path: Optional[str] = None) -> Item:
        """Validate, persist and index a new item. O(log n) + image I/O."""
        self._require_admin(user)
        fields = [("Name", name), ("Category", category), ("Manufacturer", manufacturer),
                  ("Model", model), ("Serial No.", serial_no), ("Storage Location", location)]
        for label, val in fields:
            if not str(val).strip():
                raise ValidationError("%s is required." % label)
        name, category, manufacturer = name.strip(), category.strip(), manufacturer.strip()
        model, serial_no, location = model.strip(), serial_no.strip(), location.strip()
        try:
            qty = int(str(quantity).strip())
        except ValueError:
            raise ValidationError("Quantity must be a whole number.")
        if qty < 1 or qty > 9999:
            raise ValidationError("Quantity must be between 1 and 9999.")
        if condition not in CONDITIONS:
            raise ValidationError("Condition must be one of: %s." % ", ".join(CONDITIONS))
        acquired = _parse_date(date_acquired, "Date Acquired")
        if acquired > self.today_fn():
            raise ValidationError("Date Acquired cannot be in the future.")
        if self.serials.contains(serial_no.lower()):
            raise ValidationError("Duplicate rejected: serial number '%s' already exists." % serial_no)
        if image_path:
            self.images.validate(image_path)
        item_id = self.db.execute(
            "INSERT INTO items(name,category,manufacturer,model,serial_no,quantity,available,"
            "condition,location,date_acquired) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (name, category, manufacturer, model, serial_no, qty, qty, condition, location,
             acquired.isoformat()))
        image_file = None
        if image_path:
            image_file = self.images.store(item_id, image_path)
            self.db.execute("UPDATE items SET image_file=? WHERE item_id=?", (image_file, item_id))
        item = Item(item_id, name, category, manufacturer, model, serial_no, qty, qty,
                    condition, location, acquired.isoformat(), image_file)
        self._index_item(item)
        self.waitlists.insert(item_id, Queue())
        audit.info("ADD user=%s item=%d name=%s qty=%d", user.username, item_id, name, qty)
        return item

    def replace_image(self, user: User, item_id: int, image_path: str) -> None:
        """Admin: swap an item's photo and delete the old file. O(1) + image I/O."""
        self._require_admin(user)
        item = self.items.get(item_id)
        if item is None:
            raise ValidationError("Item not found.")
        new = self.images.store(item_id, image_path)
        self.images.delete(item.image_file)
        item.image_file = new
        self.db.execute("UPDATE items SET image_file=? WHERE item_id=?", (new, item_id))
        audit.info("IMAGE_REPLACE user=%s item=%d", user.username, item_id)

    def delete_item(self, user: User, item_id: int) -> None:
        """Admin: delete an item with no active loans, its waitlist and image.
        O(log n) index removal + O(L) active-loan scan."""
        self._require_admin(user)
        item = self.items.get(item_id)
        if item is None:
            raise ValidationError("Item not found.")
        if self.active_loans.find(lambda l: l.item_id == item_id):
            raise ValidationError("Cannot delete an item that has active loans.")
        self._unindex_item(item)
        self.db.execute("DELETE FROM waitlist WHERE item_id=?", (item_id,))
        self.db.execute("DELETE FROM items WHERE item_id=?", (item_id,))
        self.images.delete(item.image_file)
        audit.info("DELETE user=%s item=%d name=%s", user.username, item_id, item.name)

    # ------------------------------------------------------- F3 / F4 search
    @staticmethod
    def _parse_id(text: str) -> Optional[int]:
        """'ITM-0007' / '#7' / '7' -> 7, else None. O(m)."""
        t = text.strip().upper()
        if t.startswith("ITM-"):
            t = t[4:]
        t = t.lstrip("#")
        return int(t) if t.isdigit() else None

    def search(self, text: str = "", category: str = "") -> List[Item]:
        """Exact Item ID (hash, O(1)) + name prefix (trie) + category filter.
        Results are alphabetical. O(m + k log k)."""
        text = text.strip()
        if text == "":
            found = [it for _, it in self.name_tree.in_order_traversal()]
        else:
            found, exact = [], self._parse_id(text)
            if exact is not None and self.items.contains(exact):
                found.append(self.items.get(exact))
            for _, iid in self.name_trie.search_prefix(text):
                if iid != exact:
                    found.append(self.items.get(iid))
        if category:
            found = [it for it in found if it.category == category]
        return found

    def browse(self, sort_by: str = "name") -> List[Item]:
        """A-Z (AVL in-order) or by category (stable merge sort keeps A-Z inside)."""
        ordered = [it for _, it in self.name_tree.in_order_traversal()]
        if sort_by == "category":
            return merge_sort(ordered, key=lambda i: i.category.lower())
        return ordered

    def name_range(self, low: str, high: str) -> List[Item]:
        """Items whose lower-cased name lies in [low, high]. AVL range query."""
        pairs = self.name_tree.range_query((low.lower(), 0), (high.lower() + "\uffff", 1 << 60))
        return [it for _, it in pairs]

    def categories(self) -> List[str]:
        """Distinct categories, alphabetical. O(n) + O(c log c)."""
        seen, out = HashTable(), []
        for _, it in self.name_tree.in_order_traversal():
            if not seen.contains(it.category):
                seen.insert(it.category, True)
                out.append(it.category)
        return merge_sort(out, key=lambda c: c.lower())

    def get_item(self, item_id: int) -> Optional[Item]:
        """Item by ID via the hash table. O(1) average."""
        return self.items.get(item_id)

    def get_by_serial(self, serial: str) -> Optional[Item]:
        """Item by serial number via the hash index. O(1) average."""
        iid = self.serials.get(serial.strip().lower())
        return self.items.get(iid) if iid is not None else None

    # ------------------------------------------------------- F5 / F6 borrow
    def _create_loan(self, item: Item, bid: str, name: str, role: str,
                     purpose: str, due: str) -> Loan:
        item.available -= 1
        today = self.today()
        loan_id = self.db.execute(
            "INSERT INTO loans(item_id,borrower_id,borrower_name,role,purpose,borrowed_date,"
            "due_date,status) VALUES(?,?,?,?,?,?,?,'active')",
            (item.item_id, bid, name, role, purpose, today, due))
        self.db.execute("UPDATE items SET available=? WHERE item_id=?", (item.available, item.item_id))
        loan = Loan(loan_id, item.item_id, bid, name, role, purpose, today, due)
        self.active_loans.insert(loan)
        return loan

    def borrow(self, user: User, item_id: int, borrower_id: str, borrower_name: str,
               role: str, purpose: str, due_date: str) -> Tuple[str, object]:
        """Borrow one unit, or join the FIFO waitlist when none is available.
        Returns ('loan', Loan) or ('waitlist', position). O(1) + O(n) duplicate check."""
        item = self.items.get(item_id)
        if item is None:
            raise ValidationError("Item not found.")
        bid, name, purpose = borrower_id.strip(), borrower_name.strip(), purpose.strip()
        if not bid or not name or not purpose:
            raise ValidationError("ID number, name and purpose are required.")
        if role not in ROLES:
            raise ValidationError("Role must be Student or Faculty.")
        if not user.is_admin and bid != user.id_number:
            raise ValidationError("You can only borrow under your own ID number.")
        due = _parse_date(due_date, "Due date")
        if due < self.today_fn():
            raise ValidationError("Due date cannot be in the past.")
        if item.available > 0:
            loan = self._create_loan(item, bid, name, role, purpose, due.isoformat())
            audit.info("BORROW user=%s item=%d loan=%d borrower=%s", user.username, item_id,
                       loan.loan_id, bid)
            return "loan", loan
        q = self.waitlists.get(item_id)
        if any(e.borrower_id == bid for e in q.to_list()):
            raise ValidationError("This borrower is already on the waitlist for this item.")
        wid = self.db.execute(
            "INSERT INTO waitlist(item_id,borrower_id,borrower_name,role,purpose,due_date,"
            "requested_on,status) VALUES(?,?,?,?,?,?,?,'waiting')",
            (item_id, bid, name, role, purpose, due.isoformat(), self.today()))
        q.enqueue(WaitEntry(wid, item_id, bid, name, role, purpose, due.isoformat(), self.today()))
        audit.info("WAITLIST user=%s item=%d borrower=%s pos=%d", user.username, item_id, bid, len(q))
        return "waitlist", len(q)

    def waitlist_for(self, item_id: int) -> List[WaitEntry]:
        """FIFO snapshot of an item's waitlist. O(w)."""
        q = self.waitlists.get(item_id)
        return q.to_list() if q else []

    def waitlist_board(self) -> List[Tuple[Item, List[WaitEntry]]]:
        """Notification board: every item with people waiting. O(n)."""
        out = []
        for _, it in self.name_tree.in_order_traversal():
            entries = self.waitlist_for(it.item_id)
            if entries:
                out.append((it, entries))
        return out

    # ------------------------------------------------------- F7 / F9 return
    def _promote(self, item: Item) -> Optional[Tuple[Loan, WaitEntry]]:
        q = self.waitlists.get(item.item_id)
        if q is None or q.is_empty() or item.available <= 0:
            return None
        e = q.dequeue()
        due = e.due_date
        if due < self.today():
            due = (self.today_fn() + datetime.timedelta(days=7)).isoformat()
        loan = self._create_loan(item, e.borrower_id, e.borrower_name, e.role, e.purpose, due)
        self.db.execute("UPDATE waitlist SET status='promoted' WHERE wait_id=?", (e.wait_id,))
        msg = "%s (ID %s) is next in line: '%s' was assigned to them (due %s)." % (
            e.borrower_name, e.borrower_id, item.name, due)
        self.notices.append(msg)
        audit.info("PROMOTE item=%d borrower=%s loan=%d", item.item_id, e.borrower_id, loan.loan_id)
        return loan, e

    def my_loans(self, user: User) -> List[Loan]:
        """Active loans (all for admin, own for others), soonest due first. O(L log L)."""
        loans = [l for l in self.active_loans.traverse()
                 if user.is_admin or l.borrower_id == user.id_number]
        return merge_sort(loans, key=lambda l: l.due_date)

    def return_loan(self, user: User, loan_id: int, condition: str) -> Optional[Loan]:
        """Return a loan, restore availability, process the waitlist and push
        an undo record. Returns the promoted Loan (if any). O(n) find + O(1)."""
        if condition not in RETURN_CONDITIONS:
            raise ValidationError("Return condition must be Good, Damaged or Lost.")
        loan = self.active_loans.find(lambda l: l.loan_id == loan_id)
        if loan is None:
            raise ValidationError("Active loan not found.")
        if not user.is_admin and loan.borrower_id != user.id_number:
            raise ValidationError("You can only return items you borrowed.")
        item = self.items.get(loan.item_id)
        self.active_loans.remove(lambda l: l.loan_id == loan_id)
        prev_cond, avail_before = item.condition, item.available
        d_qty = 0
        if condition == "Lost":
            item.quantity -= 1
            d_qty = -1
        else:
            item.available += 1
            if condition == "Damaged":
                item.condition = "Damaged"
        loan.return_date, loan.return_condition, loan.status = self.today(), condition, "returned"
        self.db.execute("UPDATE loans SET return_date=?,return_condition=?,status='returned' "
                        "WHERE loan_id=?", (loan.return_date, condition, loan_id))
        self.db.execute("UPDATE items SET quantity=?,available=?,condition=? WHERE item_id=?",
                        (item.quantity, item.available, item.condition, item.item_id))
        promoted = self._promote(item)
        self.undo_stack.push(ReturnRecord(
            loan, item.available - avail_before, d_qty, prev_cond,
            promoted[0].loan_id if promoted else None,
            promoted[1].wait_id if promoted else None))
        audit.info("RETURN user=%s loan=%d item=%d condition=%s", user.username, loan_id,
                   item.item_id, condition)
        return promoted[0] if promoted else None

    def can_undo(self) -> bool:
        """True if a return can be undone. O(1)."""
        return not self.undo_stack.is_empty()

    def undo_last_return(self, user: User) -> str:
        """Reverse the most recent return (pop the stack). O(n)."""
        if self.undo_stack.is_empty():
            raise ValidationError("There is no return to undo.")
        rec: ReturnRecord = self.undo_stack.peek()
        loan = rec.loan
        if not user.is_admin and loan.borrower_id != user.id_number:
            raise ValidationError("You can only undo your own return.")
        item = self.items.get(loan.item_id)
        if item is None:
            self.undo_stack.pop()
            raise ValidationError("Cannot undo: the item no longer exists.")
        if rec.promoted_loan_id is not None and not self.active_loans.find(
                lambda l: l.loan_id == rec.promoted_loan_id):
            raise ValidationError("Cannot undo: the promoted borrower already returned the item.")
        if item.available - rec.d_avail < 0:
            raise ValidationError("Cannot undo: the returned unit has since been borrowed.")
        self.undo_stack.pop()
        if rec.promoted_loan_id is not None:
            self.active_loans.remove(lambda l: l.loan_id == rec.promoted_loan_id)
            self.db.execute("DELETE FROM loans WHERE loan_id=?", (rec.promoted_loan_id,))
            self.db.execute("UPDATE waitlist SET status='waiting' WHERE wait_id=?",
                            (rec.promoted_wait_id,))
            self.waitlists.insert(item.item_id, self._load_queue(item.item_id))
        item.available -= rec.d_avail
        item.quantity -= rec.d_qty
        item.condition = rec.prev_condition
        loan.return_date = loan.return_condition = None
        loan.status = "active"
        self.active_loans.insert(loan)
        self.db.execute("UPDATE loans SET return_date=NULL,return_condition=NULL,status='active' "
                        "WHERE loan_id=?", (loan.loan_id,))
        self.db.execute("UPDATE items SET quantity=?,available=?,condition=? WHERE item_id=?",
                        (item.quantity, item.available, item.condition, item.item_id))
        audit.info("UNDO_RETURN user=%s loan=%d item=%d", user.username, loan.loan_id, item.item_id)
        return "Return of '%s' by %s was undone." % (item.name, loan.borrower_name)

    # ------------------------------------------------------- F8 overdue
    def overdue(self) -> List[Loan]:
        """Overdue active loans, most overdue first. Build heap O(n), then
        k extractions O(k log n)."""
        today = self.today()
        heap = MinHeap()
        heap.heapify([(l.due_date, l) for l in self.active_loans.traverse() if l.due_date < today])
        out = []
        while not heap.is_empty():
            out.append(heap.extract_min()[1])
        return out

    def days_overdue(self, loan: Loan) -> int:
        """Whole days past the due date. O(1)."""
        return (self.today_fn() - datetime.date.fromisoformat(loan.due_date)).days

    # ------------------------------------------------------- F10 reports
    def _history_loans(self) -> List[Loan]:
        return [Loan(**{k: r[k] for k in r.keys()})
                for r in self.db.query("SELECT * FROM loans ORDER BY loan_id")]

    def export_history_csv(self, user: User, path: str, sort_key: str = "borrowed_date") -> int:
        """Stable merge sort + binary search of item names. O(n log n)."""
        self._require_admin(user)
        if sort_key not in ("borrowed_date", "due_date", "borrower_name", "item_id", "status"):
            raise ValidationError("Unsupported sort key.")
        inv = merge_sort(list(self.items.values()), key=lambda i: i.item_id)
        loans = merge_sort(self._history_loans(), key=lambda l: getattr(l, sort_key))
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Loan ID", "Item ID", "Item", "Borrower ID", "Borrower", "Role", "Purpose",
                        "Borrowed", "Due", "Returned", "Return Condition", "Status"])
            for l in loans:
                pos = binary_search(inv, l.item_id, key=lambda i: i.item_id)
                nm = inv[pos].name if pos >= 0 else "(deleted item)"
                w.writerow([l.loan_id, l.item_id, nm, l.borrower_id, l.borrower_name, l.role,
                            l.purpose, l.borrowed_date, l.due_date, l.return_date or "",
                            l.return_condition or "", l.status])
        audit.info("EXPORT_HISTORY user=%s rows=%d", user.username, len(loans))
        return len(loans)

    def export_inventory_csv(self, user: User, path: str, sort_key: str = "name") -> int:
        """Admin: export inventory to CSV, stable merge-sorted by sort_key. O(n log n)."""
        self._require_admin(user)
        rows = merge_sort(list(self.items.values()), key=lambda i: str(getattr(i, sort_key)).lower())
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Item ID", "Name", "Category", "Manufacturer", "Model", "Serial No.",
                        "Quantity", "Available", "Condition", "Location", "Date Acquired", "Image"])
            for i in rows:
                w.writerow([i.item_id, i.name, i.category, i.manufacturer, i.model, i.serial_no,
                            i.quantity, i.available, i.condition, i.location, i.date_acquired,
                            i.image_file or ""])
        audit.info("EXPORT_INVENTORY user=%s rows=%d", user.username, len(rows))
        return len(rows)
