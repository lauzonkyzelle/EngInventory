"""Integration tests: borrow / waitlist / return / undo / overdue / reports / backup."""
import csv
import datetime
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from src.app_paths import Paths
from src.db.db_manager import Database
from src.services import backup_service
from src.services.auth import AuthService
from src.services.bootstrap import bootstrap
from src.services.inventory_service import InventoryService
from src.models.models import User, ValidationError


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.paths = Paths(Path(self.tmp.name) / "app")
        bootstrap(self.paths)
        self.db = Database(self.paths.db)
        self.now = datetime.date(2026, 6, 1)
        self.svc = InventoryService(self.db, self.paths, today_fn=lambda: self.now)
        self.auth = AuthService(self.db)
        self.admin = self.auth.login("admin", "Admin@123")
        self.stu = self.auth.login("student1", "Student@123")

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def img(self, name="x.png", size=(50, 50)):
        p = Path(self.tmp.name) / name
        Image.new("RGB", size, (10, 20, 30)).save(p)
        return str(p)

    def borrow(self, item_id, bid="B1", name="Bob", due="2026-06-10"):
        return self.svc.borrow(self.admin, item_id, bid, name, "Student", "Lab work", due)


class TestAuthAndItems(Base):
    def test_auth(self):
        self.assertIsNone(self.auth.login("admin", "wrong"))
        self.assertTrue(self.admin.is_admin)
        row = self.db.query("SELECT pw_hash, salt FROM users WHERE username='admin'")[0]
        self.assertNotIn("Admin@123", row["pw_hash"])
        self.assertEqual(len(row["salt"]), 32)
        with self.assertRaises(ValidationError):
            self.auth.create_user("admin", "abcdef", "X", "1", "Student")

    def test_add_item_image_and_duplicates(self):
        it = self.svc.add_item(self.admin, "Probe", "Electronics", "M", "P1", "SN-X", "2", "Good",
                               "Lab", "2025-01-01", self.img())
        self.assertRegex(it.image_file, r"^%d_[0-9a-f]{8}\.png$" % it.item_id)
        self.assertTrue((self.paths.images / it.image_file).exists())
        self.assertTrue((self.paths.thumbs / it.image_file).exists())
        with self.assertRaises(ValidationError):
            self.svc.add_item(self.admin, "Other", "C", "M", "P", "sn-x", "1", "Good", "L", "2025-01-01")
        with self.assertRaises(ValidationError):
            self.svc.add_item(self.stu, "A", "C", "M", "P", "S1", "1", "Good", "L", "2025-01-01")
        with self.assertRaises(ValidationError):
            self.svc.add_item(self.admin, "", "C", "M", "P", "S2", "1", "Good", "L", "2025-01-01")
        with self.assertRaises(ValidationError):
            self.svc.add_item(self.admin, "A", "C", "M", "P", "S3", "0", "Good", "L", "2025-01-01")
        with self.assertRaises(ValidationError):
            self.svc.add_item(self.admin, "A", "C", "M", "P", "S4", "1", "Good", "L", "2099-01-01")
        big = Path(self.tmp.name) / "big.png"
        big.write_bytes(b"0" * (2 * 1024 * 1024 + 1))
        with self.assertRaises(ValidationError):
            self.svc.add_item(self.admin, "A", "C", "M", "P", "S5", "1", "Good", "L", "2025-01-01", str(big))
        old = it.image_file
        self.svc.replace_image(self.admin, it.item_id, self.img("y.png"))
        self.assertFalse((self.paths.images / old).exists())
        self.svc.delete_item(self.admin, it.item_id)
        self.assertEqual(list(self.paths.images.glob("%d_*" % it.item_id)), [])
        self.assertIsNone(self.svc.get_item(it.item_id))

    def test_search_browse(self):
        names = [i.name for i in self.svc.search("dig")]
        self.assertEqual(names, ["Digital Multimeter", "Digital Oscilloscope"])
        self.assertEqual(self.svc.search("2")[0].item_id, 2)       # exact ID first
        self.assertEqual(self.svc.search("ITM-0003")[0].item_id, 3)
        self.assertEqual(len(self.svc.search("", "Tools")), 2)
        a = [i.name for i in self.svc.browse("name")]
        self.assertEqual(a, sorted(a, key=str.lower))
        cats = [i.category for i in self.svc.browse("category")]
        self.assertEqual(cats, sorted(cats, key=str.lower))
        self.assertEqual(self.svc.categories(), ["Electronics", "Measuring", "Tools"])
        self.assertEqual(len(self.svc.name_range("a", "f")), 4)
        self.assertEqual(self.svc.get_by_serial("flk-0002").name, "Digital Multimeter")


class TestLoans(Base):
    def test_borrow_waitlist_return_undo(self):
        cam = 8  # Thermal Camera, quantity 1
        kind, loan = self.borrow(cam, "B1", "Bob")
        self.assertEqual((kind, self.svc.get_item(cam).available), ("loan", 0))
        self.assertEqual(self.borrow(cam, "B2", "Beth")[1], 1)       # waitlist pos 1
        self.assertEqual(self.borrow(cam, "B3", "Bill")[1], 2)       # FIFO
        with self.assertRaises(ValidationError):
            self.borrow(cam, "B2", "Beth")                           # duplicate wait
        promoted = self.svc.return_loan(self.admin, loan.loan_id, "Good")
        self.assertEqual(promoted.borrower_id, "B2")                 # first in queue
        self.assertEqual(self.svc.get_item(cam).available, 0)
        self.assertEqual(len(self.svc.waitlist_for(cam)), 1)
        self.assertTrue(self.svc.notices)
        self.svc.undo_last_return(self.admin)                        # F9
        self.assertEqual([e.borrower_id for e in self.svc.waitlist_for(cam)], ["B2", "B3"])
        active = [l.borrower_id for l in self.svc.active_loans.traverse()]
        self.assertEqual(active, ["B1"])
        with self.assertRaises(ValidationError):
            self.svc.undo_last_return(self.admin)                    # stack empty

    def test_return_conditions(self):
        _, l1 = self.borrow(2, "B1")
        self.svc.return_loan(self.admin, l1.loan_id, "Damaged")
        it = self.svc.get_item(2)
        self.assertEqual((it.condition, it.available, it.quantity), ("Damaged", 8, 8))
        self.svc.undo_last_return(self.admin)
        self.assertEqual((it.condition, it.available), ("Good", 7))
        self.svc.return_loan(self.admin, l1.loan_id, "Lost")
        self.assertEqual((it.quantity, it.available), (7, 7))
        self.svc.undo_last_return(self.admin)
        self.assertEqual((it.quantity, it.available), (8, 7))
        with self.assertRaises(ValidationError):
            self.svc.return_loan(self.admin, l1.loan_id, "Broken")

    def test_roles_and_validation(self):
        with self.assertRaises(ValidationError):   # student cannot borrow for someone else
            self.svc.borrow(self.stu, 2, "OTHER", "X", "Student", "p", "2026-06-10")
        _, loan = self.svc.borrow(self.stu, 2, self.stu.id_number, "Juan", "Student", "p", "2026-06-10")
        other = User(99, "s2", "S Two", "9999", "Student")
        with self.assertRaises(ValidationError):
            self.svc.return_loan(other, loan.loan_id, "Good")
        self.assertEqual(len(self.svc.my_loans(self.stu)), 1)
        self.assertEqual(len(self.svc.my_loans(other)), 0)
        with self.assertRaises(ValidationError):
            self.borrow(2, due="2026-05-01")      # past due date
        with self.assertRaises(ValidationError):
            self.borrow(2, due="June 5")          # bad format
        with self.assertRaises(ValidationError):
            self.svc.delete_item(self.admin, 2)   # active loan blocks delete

    def test_overdue_heap_and_persistence(self):
        self.borrow(2, "A", "A", "2026-06-05")
        self.borrow(3, "B", "B", "2026-06-02")
        self.borrow(4, "C", "C", "2026-06-20")
        self.now = datetime.date(2026, 6, 10)
        od = self.svc.overdue()
        self.assertEqual([l.borrower_id for l in od], ["B", "A"])   # most overdue first
        self.assertEqual(self.svc.days_overdue(od[0]), 8)
        svc2 = InventoryService(self.db, self.paths, today_fn=lambda: self.now)  # reload from SQLite
        self.assertEqual(len(svc2.active_loans), 3)
        self.assertEqual(svc2.get_item(2).available, 7)


class TestReportsBackup(Base):
    def test_exports_and_backup(self):
        _, l = self.borrow(2, "B1", "Bob")
        self.borrow(3, "A0", "Al")
        out = Path(self.tmp.name) / "h.csv"
        self.assertEqual(self.svc.export_history_csv(self.admin, str(out), "borrower_name"), 2)
        with open(out, encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        self.assertEqual(rows[1][4], "Al")
        self.assertEqual(rows[1][2], "Function Generator")
        inv = Path(self.tmp.name) / "i.csv"
        self.assertEqual(self.svc.export_inventory_csv(self.admin, str(inv)), 8)
        with self.assertRaises(ValidationError):
            self.svc.export_history_csv(self.stu, str(out))
        zip_path = str(Path(self.tmp.name) / "b.zip")
        backup_service.create_backup(self.paths, self.db.conn, zip_path)
        self.svc.delete_item(self.admin, 5)
        self.db.close()
        backup_service.restore_backup(self.paths, zip_path)
        self.db = Database(self.paths.db)
        svc = InventoryService(self.db, self.paths, today_fn=lambda: self.now)
        self.assertIsNotNone(svc.get_item(5))
        self.assertEqual(len(svc.active_loans), 2)
        restored = svc.get_item(5).image_file
        self.assertTrue((self.paths.thumbs / restored).exists())  # thumbnail regenerated
        bad = Path(self.tmp.name) / "bad.zip"
        bad.write_text("nope")
        with self.assertRaises(ValidationError):
            backup_service.restore_backup(self.paths, str(bad))


if __name__ == "__main__":
    unittest.main()
