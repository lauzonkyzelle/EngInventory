"""F12 Backup and Restore: database and image archive management."""

import logging
import shutil
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path, PurePosixPath

from src.app_paths import Paths
from src.models.models import ValidationError
from src.services.image_service import ImageService


log = logging.getLogger("backup")

DATABASE_FILENAME = "inventory.db"
IMAGE_FOLDER = "images"


def create_backup(
    paths: Paths,
    db_conn: sqlite3.Connection,
    dest_zip: str,
) -> str:
    """
    Create a consistent backup of the database and stored images.

    The SQLite backup API ensures that the database snapshot is
    consistent, including when the database uses WAL mode.

    Args:
        paths: Application storage paths.
        db_conn: Active SQLite database connection.
        dest_zip: Destination ZIP archive path.

    Returns:
        str: The destination backup archive path.

    Complexity:
        O(s), where s is the total size of the database and images.
    """
    paths.root.mkdir(parents=True, exist_ok=True)
    paths.images.mkdir(parents=True, exist_ok=True)

    destination = Path(dest_zip)
    destination.parent.mkdir(parents=True, exist_ok=True)

    temporary_zip = None

    try:
        with tempfile.TemporaryDirectory(
            prefix="backup_",
            dir=str(paths.root),
        ) as temp_dir:
            snapshot_path = Path(temp_dir) / DATABASE_FILENAME

            with closing(
                sqlite3.connect(str(snapshot_path))
            ) as snapshot:
                db_conn.backup(snapshot)

            with tempfile.NamedTemporaryFile(
                prefix="backup_",
                suffix=".zip",
                dir=str(destination.parent),
                delete=False,
            ) as temp_file:
                temporary_zip = Path(temp_file.name)

            with zipfile.ZipFile(
                temporary_zip,
                "w",
                compression=zipfile.ZIP_DEFLATED,
            ) as archive:
                archive.write(
                    snapshot_path,
                    DATABASE_FILENAME,
                )

                for image_path in paths.images.iterdir():
                    if image_path.is_file():
                        archive.write(
                            image_path,
                            f"{IMAGE_FOLDER}/{image_path.name}",
                        )

        temporary_zip.replace(destination)

    except (OSError, sqlite3.Error, zipfile.BadZipFile) as error:
        if temporary_zip is not None:
            temporary_zip.unlink(missing_ok=True)

        log.exception("BACKUP_FAILED")

        raise ValidationError(
            "Could not create the backup archive."
        ) from error

    log.info("BACKUP_CREATED %s", destination)

    return str(destination)


def validate_backup(src_zip: str) -> None:
    """
    Validate a backup archive and reject unsafe file paths.

    Args:
        src_zip: Path to the selected ZIP archive.

    Raises:
        ValidationError: If the archive is invalid or unsafe.

    Complexity:
        O(n), where n is the number of archive entries.
    """
    source = Path(src_zip)

    if not source.is_file() or not zipfile.is_zipfile(source):
        raise ValidationError(
            "The selected file is not a valid backup archive."
        )

    try:
        with zipfile.ZipFile(source, "r") as archive:
            names = set()

            for entry in archive.infolist():
                name = entry.filename
                archive_path = PurePosixPath(name)

                if (
                    not name
                    or "\\" in name
                    or archive_path.is_absolute()
                    or ".." in archive_path.parts
                    or entry.is_dir()
                    and name != f"{IMAGE_FOLDER}/"
                ):
                    raise ValidationError(
                        "Backup contains unsafe paths."
                    )

                if name in names:
                    raise ValidationError(
                        "Backup contains duplicate entries."
                    )

                names.add(name)

                if name != DATABASE_FILENAME:
                    if (
                        not name.startswith(f"{IMAGE_FOLDER}/")
                        or len(archive_path.parts) != 2
                        or archive_path.name in ("", ".", "..")
                    ):
                        raise ValidationError(
                            "Backup contains unexpected files."
                        )

            if DATABASE_FILENAME not in names:
                raise ValidationError(
                    "Backup is missing inventory.db."
                )

    except zipfile.BadZipFile as error:
        raise ValidationError(
            "The selected backup archive is corrupted."
        ) from error


def restore_backup(paths: Paths, src_zip: str) -> None:
    """
    Restore the database and images from a validated backup.

    Files are extracted into a staging directory and the database
    is verified before replacing the current application data.

    The caller must close the active database connection first.
    The application should restart after restoration.

    Args:
        paths: Application storage paths.
        src_zip: Source backup archive.

    Raises:
        ValidationError: If the backup cannot be restored.

    Complexity:
        O(s), where s is the total size of the backup.
    """
    validate_backup(src_zip)

    paths.root.mkdir(parents=True, exist_ok=True)

    source = Path(src_zip)

    try:
        with tempfile.TemporaryDirectory(
            prefix="restore_",
            dir=str(paths.root),
        ) as temp_dir:
            stage = Path(temp_dir)

            new_db = stage / DATABASE_FILENAME
            new_images = stage / IMAGE_FOLDER

            new_images.mkdir()

            with zipfile.ZipFile(source, "r") as archive:
                archive.extract(
                    DATABASE_FILENAME,
                    stage,
                )

                for entry in archive.infolist():
                    if (
                        entry.filename.startswith(
                            f"{IMAGE_FOLDER}/"
                        )
                        and not entry.is_dir()
                    ):
                        image_name = PurePosixPath(
                            entry.filename
                        ).name

                        with archive.open(entry) as source_file:
                            with open(
                                new_images / image_name,
                                "wb",
                            ) as destination_file:
                                shutil.copyfileobj(
                                    source_file,
                                    destination_file,
                                )

            _verify_sqlite(new_db)

            _replace_data(
                paths,
                new_db,
                new_images,
                stage,
            )

    except ValidationError:
        raise
    except (
        OSError,
        sqlite3.Error,
        zipfile.BadZipFile,
        RuntimeError,
    ) as error:
        log.exception("RESTORE_FAILED")

        raise ValidationError(
            "Could not restore the selected backup."
        ) from error

    try:
        ImageService(paths).rebuild_thumbnails()
    except (OSError, ValueError) as error:
        log.exception("THUMBNAIL_REBUILD_FAILED")

        raise ValidationError(
            "Backup restored, but thumbnails could not "
            "be regenerated."
        ) from error

    log.info("RESTORE_COMPLETED %s", source)


def _replace_data(
    paths: Paths,
    new_db: Path,
    new_images: Path,
    stage: Path,
) -> None:
    """
    Replace existing database and images with staged backup data.

    Existing files are retained in the staging directory until
    the replacement succeeds, allowing rollback on failure.

    Complexity:
        O(1) directory and file rename operations, excluding
        filesystem overhead.
    """
    old_db = stage / "previous_inventory.db"
    old_images = stage / "previous_images"
    old_thumbs = stage / "previous_thumbnails"

    database_sidecars = (
        Path(f"{paths.db}-wal"),
        Path(f"{paths.db}-shm"),
    )

    database_moved = False
    images_moved = False
    thumbs_moved = False
    new_database_installed = False
    new_images_installed = False

    paths.db.parent.mkdir(parents=True, exist_ok=True)
    paths.images.parent.mkdir(parents=True, exist_ok=True)

    try:
        for sidecar in database_sidecars:
            sidecar.unlink(missing_ok=True)

        if paths.db.exists():
            paths.db.replace(old_db)
            database_moved = True

        if paths.images.exists():
            paths.images.replace(old_images)
            images_moved = True

        if paths.thumbs.exists():
            paths.thumbs.replace(old_thumbs)
            thumbs_moved = True

        new_db.replace(paths.db)
        new_database_installed = True

        new_images.replace(paths.images)
        new_images_installed = True

        paths.thumbs.mkdir(parents=True, exist_ok=True)

    except OSError:
        if new_database_installed:
            paths.db.unlink(missing_ok=True)

        if new_images_installed:
            shutil.rmtree(paths.images, ignore_errors=True)

        if database_moved:
            old_db.replace(paths.db)

        if images_moved:
            old_images.replace(paths.images)

        if thumbs_moved:
            old_thumbs.replace(paths.thumbs)

        raise


def _verify_sqlite(path: Path) -> None:
    """
    Verify SQLite integrity and required EngInventory tables.

    Args:
        path: Database file to verify.

    Raises:
        ValidationError: If the database is corrupt or incomplete.

    Complexity:
        O(n), depending on the database size and integrity check.
    """
    try:
        with closing(sqlite3.connect(str(path))) as connection:
            result = connection.execute(
                "PRAGMA integrity_check"
            ).fetchone()

            if result is None or result[0] != "ok":
                raise ValidationError(
                    "Backup database failed its integrity check."
                )

            connection.execute(
                "SELECT COUNT(*) FROM items"
            ).fetchone()

            connection.execute(
                "SELECT COUNT(*) FROM loans"
            ).fetchone()

    except sqlite3.Error as error:
        raise ValidationError(
            "Backup database is corrupt or is not an "
            "EngInventory database."
        ) from error
