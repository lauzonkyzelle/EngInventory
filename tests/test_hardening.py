"""Tests for restore safety, password/ID rules, image handling and DB indexes."""
import tempfile
import unittest
import zipfile
from pathlib import Path

from PIL import Image

from src.app_paths import Paths
from src.db.db_manager import Database
from src.models.models import ValidationError
from src.services import backup_service
from src.services.auth import AuthService
from src.services.bootstrap import bootstrap
from src.services.image_service import ImageService
from src.services.inventory_service import InventoryService


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.paths = Paths(self.root / "app")
        bootstrap(self.paths)
        self.db = Database(self.paths.db)
        self.auth = AuthService(self.db)

    def tearDown(self):
        try:
            self.db.close()
        except Exception:
            pass
        self.tmp.cleanup()


class TestRestoreSafety(Base):
    def _count_items(self):
        c = Database(self.paths.db)
        n = c.query("SELECT COUNT(*) FROM items")[0][0]
        c.close()
        return n

    def test_bad_zip_leaves_data_untouched(self):
        bad = self.root / "bad.zip"
        bad.write_bytes(b"not a zip")
        images_before = sorted(f.name for f in self.paths.images.iterdir())
        self.db.close()
        with self.assertRaises(ValidationError):
            backup_service.restore_backup(self.paths, str(bad))
        self.assertEqual(self._count_items(), 8)
        self.assertEqual(sorted(f.name for f in self.paths.images.iterdir()), images_before)

    def test_corrupt_database_in_zip_is_rejected_before_swap(self):
        bad = self.root / "corrupt.zip"
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("inventory.db", b"this is not sqlite at all" * 50)
        images_before = sorted(f.name for f in self.paths.images.iterdir())
        self.db.close()
        with self.assertRaises(ValidationError):
            backup_service.restore_backup(self.paths, str(bad))
        self.assertEqual(self._count_items(), 8)
        self.assertEqual(sorted(f.name for f in self.paths.images.iterdir()), images_before)
        self.assertEqual([p.name for p in self.paths.root.iterdir() if p.name.startswith("restore_")], [])

    def test_good_backup_round_trip(self):
        z = self.root / "good.zip"
        backup_service.create_backup(self.paths, self.db.conn, str(z))
        self.assertFalse((self.paths.root / "_snapshot.db").exists())
        self.db.execute("DELETE FROM items WHERE item_id=1")
        self.db.close()
        backup_service.restore_backup(self.paths, str(z))
        self.assertEqual(self._count_items(), 8)
        self.assertEqual(len(list(self.paths.thumbs.iterdir())), 8)


class TestAuthRules(Base):
    def test_duplicate_id_number_rejected(self):
        with self.assertRaises(ValidationError):
            self.auth.create_user("imposter", "secret1", "Fake Juan", "2024-0001", "Student")

    def test_change_password(self):
        u = self.auth.login("student1", "Student@123")
        with self.assertRaises(ValidationError):
            self.auth.change_password(u, "wrong", "newpass1")
        with self.assertRaises(ValidationError):
            self.auth.change_password(u, "Student@123", "123")
        with self.assertRaises(ValidationError):
            self.auth.change_password(u, "Student@123", "Student@123")
        self.auth.change_password(u, "Student@123", "newpass1")
        self.assertIsNone(self.auth.login("student1", "Student@123"))
        self.assertIsNotNone(self.auth.login("student1", "newpass1"))

    def test_password_never_stored_plain(self):
        row = self.db.query("SELECT salt, pw_hash FROM users WHERE username='admin'")[0]
        self.assertNotIn("Admin@123", row["pw_hash"])
        self.assertEqual(len(row["salt"]), 32)


class TestImages(Base):
    def test_exif_rotation_applied_to_thumbnail(self):
        src = self.root / "tall.jpg"
        im = Image.new("RGB", (400, 100), (200, 30, 30))
        exif = Image.Exif()
        exif[0x0112] = 6  # rotate 270 -> becomes portrait
        im.save(src, "JPEG", exif=exif)
        name = ImageService(self.paths).store(99, str(src))
        with Image.open(self.paths.thumbs / name) as t:
            self.assertGreater(t.height, t.width)

    def test_failed_thumbnail_leaves_no_orphan(self):
        svc = ImageService(self.paths)
        src = self.root / "ok.png"
        Image.new("RGB", (50, 50)).save(src)
        svc._thumbnail = lambda n: (_ for _ in ()).throw(OSError("boom"))
        before = len(list(self.paths.images.iterdir()))
        with self.assertRaises(ValidationError):
            svc.store(5, str(src))
        self.assertEqual(len(list(self.paths.images.iterdir())), before)

    def test_size_and_type_limits(self):
        big = self.root / "big.png"
        big.write_bytes(b"0" * (2 * 1024 * 1024 + 1))
        with self.assertRaises(ValidationError):
            ImageService.validate(str(big))
        gif = self.root / "x.gif"
        gif.write_bytes(b"GIF89a")
        with self.assertRaises(ValidationError):
            ImageService.validate(str(gif))


class TestSchema(Base):
    def test_indexes_exist(self):
        names = [r[0] for r in self.db.query("SELECT name FROM sqlite_master WHERE type='index'")]
        for n in ("idx_loans_status", "idx_loans_item", "idx_wait_item"):
            self.assertIn(n, names)


if __name__ == "__main__":
    unittest.main()
