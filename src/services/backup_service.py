"""F12 Backup / Restore: zip the database + image folder."""
import logging
import shutil
import sqlite3
import tempfile
import zipfile
from pathlib import Path

from src.app_paths import Paths
from src.services.image_service import ImageService
from src.models.models import ValidationError

log = logging.getLogger("backup")


def create_backup(paths: Paths, db_conn: sqlite3.Connection, dest_zip: str) -> str:
    """Consistent snapshot of the DB (sqlite backup API) + images into a zip.
    O(size of data)."""
    tmp = paths.root / "_snapshot.db"
    try:
        snap = sqlite3.connect(str(tmp))
        db_conn.backup(snap)
        snap.close()
        with zipfile.ZipFile(dest_zip, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(tmp, "inventory.db")
            for f in paths.images.iterdir():
                if f.is_file():
                    z.write(f, "images/" + f.name)
    finally:
        if tmp.exists():
            tmp.unlink()
    log.info("BACKUP created %s", dest_zip)
    return dest_zip


def validate_backup(src_zip: str) -> None:
    """Raise ValidationError unless src_zip is a safe EngInventory backup. O(entries)."""
    if not zipfile.is_zipfile(src_zip):
        raise ValidationError("The selected file is not a valid backup archive.")
    with zipfile.ZipFile(src_zip) as z:
        names = z.namelist()
        if "inventory.db" not in names:
            raise ValidationError("Backup is missing inventory.db.")
        for n in names:
            if n.startswith("/") or ".." in n.split("/"):
                raise ValidationError("Backup contains unsafe paths.")


def restore_backup(paths: Paths, src_zip: str) -> None:
    """Validate, extract to a staging folder, verify the database, and only
    then swap it in. A bad archive never touches live data. Caller must close
    the DB first; the app restarts afterwards. O(size of backup)."""
    validate_backup(src_zip)
    stage = Path(tempfile.mkdtemp(prefix="restore_", dir=str(paths.root)))
    try:
        with zipfile.ZipFile(src_zip) as z:
            new_db = stage / "inventory.db"
            with z.open("inventory.db") as s_, open(new_db, "wb") as d_:
                shutil.copyfileobj(s_, d_)
            new_images = stage / "images"
            new_images.mkdir()
            for n in z.namelist():
                if n.startswith("images/") and not n.endswith("/"):
                    with z.open(n) as s_, open(new_images / Path(n).name, "wb") as d_:
                        shutil.copyfileobj(s_, d_)
        _verify_sqlite(new_db)
        # staging succeeded -> swap into place
        for ext in ("-wal", "-shm"):
            try:
                Path(str(paths.db) + ext).unlink()
            except FileNotFoundError:
                pass
        new_db.replace(paths.db)
        shutil.rmtree(paths.images, ignore_errors=True)
        shutil.rmtree(paths.thumbs, ignore_errors=True)
        new_images.replace(paths.images)
        paths.thumbs.mkdir(parents=True, exist_ok=True)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    ImageService(paths).rebuild_thumbnails()  # thumbnails are not in the zip
    log.info("RESTORE from %s", src_zip)


def _verify_sqlite(path: Path) -> None:
    """Raise ValidationError unless path is an intact EngInventory database."""
    try:
        conn = sqlite3.connect(str(path))
        try:
            ok = conn.execute("PRAGMA integrity_check").fetchone()[0]
            conn.execute("SELECT COUNT(*) FROM items").fetchone()
            conn.execute("SELECT COUNT(*) FROM loans").fetchone()
        finally:
            conn.close()
    except sqlite3.Error:
        raise ValidationError("Backup database is corrupt or not an EngInventory database.")
    if ok != "ok":
        raise ValidationError("Backup database failed its integrity check.")
