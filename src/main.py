"""Entry point: logging, single-instance lock, first-run bootstrap, login, main window."""
import logging
import sys
from pathlib import Path

if __package__ in (None, ""):  # allow `python src/main.py` and PyInstaller
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QLockFile
from PySide6.QtWidgets import QApplication, QMessageBox

from src.app_paths import Paths
from src.db.db_manager import Database
from src.services.auth import AuthService
from src.services.bootstrap import bootstrap
from src.services.inventory_service import InventoryService
from src.ui.dialogs import LoginDialog
from src.ui.main_window import MainWindow
from src.ui.theme import add_header, apply_theme


def main() -> int:
    paths = Paths()
    paths.ensure()
    logging.basicConfig(filename=str(paths.log_file), level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s %(levelname)s %(name)s %(message)s")
    app = QApplication(sys.argv)
    apply_theme(app)
    lock = QLockFile(str(paths.root / "app.lock"))
    if not lock.tryLock(100):
        QMessageBox.information(None, "Already running", "EngInventory is already running.")
        return 0
    bootstrap(paths)
    db = Database(paths.db)
    auth = AuthService(db)
    code = 0
    while True:  # Log Out returns here and shows the login window again
        login = LoginDialog(auth)
        if not login.exec() or login.user is None:
            break
        svc = InventoryService(db, paths)
        win = MainWindow(svc, auth, login.user, db)
        win.logged_out = False

        def do_logout(w: MainWindow = win, user=login.user) -> None:
            logging.getLogger("audit").info("LOGOUT user=%s", user.username)
            w.logged_out = True
            w.close()

        add_header(win, login.user, on_logout=do_logout)
        win.show()
        win.show_overdue_alert()
        code = app.exec()
        if not win.logged_out:
            break
    lock.unlock()
    return code


if __name__ == "__main__":
    sys.exit(main())
