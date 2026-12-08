"""Main window: Browse / My Loans / Waitlist board / Overdue tabs."""
import logging
import time
from pathlib import Path

from PySide6.QtCore import QDate, QSize, QStringListModel, Qt
from PySide6.QtGui import QAction, QIcon, QKeySequence, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCompleter, QFileDialog, QHBoxLayout,
                               QInputDialog, QLabel, QLineEdit, QListWidget, QMainWindow, QMessageBox,
                               QPushButton, QTableWidget, QTableWidgetItem, QTabWidget, QToolBar,
                               QVBoxLayout, QWidget, QComboBox)

from src.db.db_manager import Database
from src.dsa.hash_table import HashTable
from src.services import backup_service
from src.services.inventory_service import InventoryService
from src.models.models import RETURN_CONDITIONS, ValidationError
from src.ui.dialogs import BorrowDialog, DetailDialog, ItemFormDialog, warn

log = logging.getLogger("ui")
MAX_ROWS = 200  # rows drawn at once; keeps redraw well under 100 ms at 5,000+ items


def make_table(headers) -> QTableWidget:
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.horizontalHeader().setStretchLastSection(True)
    t.verticalHeader().setVisible(False)
    return t


class MainWindow(QMainWindow):
    """Tabbed main window; every action is routed through InventoryService."""

    def __init__(self, svc: InventoryService, auth, user, db: Database) -> None:
        super().__init__()
        self.svc, self.auth, self.user, self.db = svc, auth, user, db
        self._thumbs = HashTable()  # thumbnail filename -> QIcon (own D1, no built-in dict)
        self.setWindowTitle("School of Engineering Equipment Inventory  -  %s (%s)"
                            % (user.full_name, user.role))
        self.resize(1100, 680)
        self._build_menu()
        tabs = QTabWidget()
        tabs.addTab(self._build_browse(), "Browse && Borrow")
        tabs.addTab(self._build_loans(), "Loans && Return")
        tabs.addTab(self._build_waitlist(), "Waitlist Board")
        tabs.addTab(self._build_overdue(), "Overdue")
        self.setCentralWidget(tabs)
        self.refresh_all()

    # ------------------------------------------------------------ chrome
    def _build_menu(self) -> None:
        admin = self.user.is_admin
        self.undo_act = QAction("Undo Last Return", self)
        self.undo_act.setShortcut(QKeySequence.Undo)  # Ctrl+Z
        self.undo_act.triggered.connect(self.undo_return)
        tb = QToolBar("Main")
        tb.addAction(self.undo_act)
        self.addToolBar(tb)
        fm = self.menuBar().addMenu("&File")
        for text, fn in (("Export Inventory (CSV)...", self.export_inventory),
                         ("Export Borrowing History (CSV)...", self.export_history),
                         ("Backup...", self.backup), ("Restore...", self.restore)):
            a = QAction(text, self)
            a.triggered.connect(fn)
            a.setEnabled(admin)
            fm.addAction(a)
        fm.addSeparator()
        pw_a = QAction("Change Password...", self)
        pw_a.triggered.connect(self.change_password)
        fm.addAction(pw_a)
        quit_a = QAction("Exit", self)
        quit_a.triggered.connect(self.close)
        fm.addAction(quit_a)
        em = self.menuBar().addMenu("&Edit")
        em.addAction(self.undo_act)

    def _build_browse(self) -> QWidget:
        w, lay = QWidget(), QVBoxLayout()
        w.setLayout(lay)
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by name prefix or Item ID (e.g. 12 / ITM-0012)...")
        self.completer_model = QStringListModel([], self)
        self.completer = QCompleter(self.completer_model, self)
        self.completer.setCaseSensitivity(Qt.CaseInsensitive)
        self.completer.setFilterMode(Qt.MatchContains)
        self.search.setCompleter(self.completer)
        self.search.textChanged.connect(self.refresh_browse)
        self.cat = QComboBox()
        self.cat.currentIndexChanged.connect(self.refresh_browse)
        self.sort = QComboBox()
        self.sort.addItems(["Sort: A-Z", "Sort: Category"])
        self.sort.currentIndexChanged.connect(self.refresh_browse)
        for x, s in ((self.search, 4), (self.cat, 1), (self.sort, 1)):
            top.addWidget(x, s)
        lay.addLayout(top)
        self.browse = make_table(["Photo", "ID", "Name", "Category", "Available", "Condition", "Location"])
        self.browse.setIconSize(QSize(56, 56))
        self.browse.verticalHeader().setDefaultSectionSize(60)
        self.browse.doubleClicked.connect(self.show_details)
        lay.addWidget(self.browse)
        row = QHBoxLayout()
        self.result_lbl = QLabel("")
        row.addWidget(self.result_lbl, 1)
        buttons = [("Details", self.show_details, False), ("Borrow / Join Waitlist", self.borrow, False),
                   ("Add Item...", self.add_item, True), ("Change Image...", self.change_image, True),
                   ("Delete Item", self.delete_item, True)]
        for text, fn, admin_only in buttons:
            b = QPushButton(text)
            b.clicked.connect(fn)
            b.setVisible(self.user.is_admin or not admin_only)
            row.addWidget(b)
        lay.addLayout(row)
        return w

    def _build_loans(self) -> QWidget:
        w, lay = QWidget(), QVBoxLayout()
        w.setLayout(lay)
        self.loans = make_table(["Loan #", "Item", "Borrower", "Role", "Purpose", "Borrowed", "Due", "Status"])
        lay.addWidget(self.loans)
        b = QPushButton("Return Selected Item...")
        b.clicked.connect(self.return_item)
        lay.addWidget(b)
        return w

    def _build_waitlist(self) -> QWidget:
        w, lay = QWidget(), QVBoxLayout()
        w.setLayout(lay)
        self.wait = make_table(["Item", "Position", "Name", "ID number", "Requested", "Wants until"])
        lay.addWidget(QLabel("Who is next in line (first come, first served):"))
        lay.addWidget(self.wait)
        lay.addWidget(QLabel("Notification board (promotions this session):"))
        self.notices = QListWidget()
        lay.addWidget(self.notices)
        return w

    def _build_overdue(self) -> QWidget:
        w, lay = QWidget(), QVBoxLayout()
        w.setLayout(lay)
        self.overdue = make_table(["Loan #", "Item", "Borrower", "ID", "Due", "Days overdue"])
        lay.addWidget(self.overdue)
        b = QPushButton("Refresh Overdue List")
        b.clicked.connect(self.refresh_overdue)
        lay.addWidget(b)
        return w

    # ------------------------------------------------------------ refresh
    def _thumb(self, name):
        if not name:
            return QIcon()
        icon = self._thumbs.get(name)
        if icon is None:
            icon = QIcon(QPixmap(str(Path(self.svc.paths.thumbs) / name)))
            self._thumbs.insert(name, icon)
        return icon

    def refresh_all(self) -> None:
        cur = self.cat.currentText()
        self.cat.blockSignals(True)
        self.cat.clear()
        self.cat.addItem("All categories", "")
        for c in self.svc.categories():
            self.cat.addItem(c, c)
        i = self.cat.findText(cur)
        self.cat.setCurrentIndex(i if i >= 0 else 0)
        self.cat.blockSignals(False)
        self.refresh_browse()
        self.refresh_loans()
        self.refresh_waitlist()
        self.refresh_overdue()
        self.undo_act.setEnabled(self.svc.can_undo())

    def refresh_browse(self) -> None:
        t0 = time.perf_counter()
        text, category = self.search.text(), self.cat.currentData() or ""
        if text.strip() == "" and self.sort.currentIndex() == 1:
            items = self.svc.browse("category")
            items = [i for i in items if not category or i.category == category]
        else:
            items = self.svc.search(text, category)
        ms = (time.perf_counter() - t0) * 1000
        self.completer_model.setStringList([w for w, _ in self.svc.name_trie.search_prefix(text, 8)]
                                             if text.strip() else [])
        total = len(items)
        shown = items[:MAX_ROWS]
        self.browse.setUpdatesEnabled(False)
        self.browse.setRowCount(len(shown))
        for r, it in enumerate(shown):
            icon = QTableWidgetItem()
            icon.setIcon(self._thumb(it.image_file))
            idc = QTableWidgetItem("ITM-%04d" % it.item_id)
            idc.setData(Qt.UserRole, it.item_id)
            vals = [it.name, it.category, "%d / %d" % (it.available, it.quantity), it.condition, it.location]
            self.browse.setItem(r, 0, icon)
            self.browse.setItem(r, 1, idc)
            for c, v in enumerate(vals, 2):
                self.browse.setItem(r, c, QTableWidgetItem(v))
        self.browse.setUpdatesEnabled(True)
        render_ms = (time.perf_counter() - t0) * 1000 - ms
        more = "  - showing first %d, keep typing to narrow" % MAX_ROWS if total > MAX_ROWS else ""
        self.result_lbl.setText("%d items%s  (search %.2f ms, draw %.1f ms)" % (total, more, ms, render_ms))
        log.info("SEARCH q='%s' cat='%s' results=%d time_ms=%.3f render_ms=%.1f", text, category, total, ms, render_ms)

    def refresh_loans(self) -> None:
        loans = self.svc.my_loans(self.user)
        self.loans.setRowCount(len(loans))
        today = self.svc.today()
        for r, l in enumerate(loans):
            it = self.svc.get_item(l.item_id)
            vals = [str(l.loan_id), it.name if it else "?", "%s (%s)" % (l.borrower_name, l.borrower_id),
                    l.role, l.purpose, l.borrowed_date, l.due_date,
                    "OVERDUE" if l.due_date < today else "On loan"]
            for c, v in enumerate(vals):
                self.loans.setItem(r, c, QTableWidgetItem(v))

    def refresh_waitlist(self) -> None:
        rows = []
        for item, entries in self.svc.waitlist_board():
            for pos, e in enumerate(entries, 1):
                rows.append((item.name, str(pos), e.borrower_name, e.borrower_id, e.requested_on, e.due_date))
        self.wait.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, v in enumerate(row):
                self.wait.setItem(r, c, QTableWidgetItem(v))
        self.notices.clear()
        for n in reversed(self.svc.notices):
            self.notices.addItem(n)

    def refresh_overdue(self) -> None:
        od = self.svc.overdue()
        if not self.user.is_admin:
            od = [l for l in od if l.borrower_id == self.user.id_number]
        self.overdue.setRowCount(len(od))
        for r, l in enumerate(od):
            it = self.svc.get_item(l.item_id)
            vals = [str(l.loan_id), it.name if it else "?", l.borrower_name, l.borrower_id, l.due_date,
                    str(self.svc.days_overdue(l))]
            for c, v in enumerate(vals):
                self.overdue.setItem(r, c, QTableWidgetItem(v))

    def show_overdue_alert(self) -> None:
        """F8: shown on launch when something is overdue."""
        if self.overdue.rowCount() > 0:
            QMessageBox.warning(self, "Overdue items",
                                "%d overdue item(s). See the Overdue tab (most overdue first)."
                                % self.overdue.rowCount())

    # ------------------------------------------------------------ actions
    def _selected_item(self):
        r = self.browse.currentRow()
        if r < 0:
            warn(self, "Select an item first.")
            return None
        return self.svc.get_item(self.browse.item(r, 1).data(Qt.UserRole))

    def _guard(self, fn) -> None:
        try:
            fn()
        except ValidationError as e:
            warn(self, str(e))
        except Exception:
            log.exception("Unexpected error")
            QMessageBox.critical(self, "Error", "Unexpected error. See logs\\app.log for details.")
        self.refresh_all()

    def show_details(self, *_) -> None:
        it = self._selected_item()
        if it:
            DetailDialog(it, self.svc, self).exec()

    def borrow(self) -> None:
        it = self._selected_item()
        if not it:
            return
        today = QDate.currentDate()
        dlg = BorrowDialog(it, self.user, today, self)
        if dlg.exec():
            def run():
                kind, res = self.svc.borrow(self.user, it.item_id, *dlg.values())
                if kind == "loan":
                    QMessageBox.information(self, "Borrowed", "Loan #%d created. Due %s." % (res.loan_id, res.due_date))
                else:
                    QMessageBox.information(self, "Waitlist", "No units available. You are #%d in the queue." % res)
            self._guard(run)

    def add_item(self) -> None:
        dlg = ItemFormDialog(QDate.currentDate(), self)
        if dlg.exec():
            def run():
                it = self.svc.add_item(self.user, **dlg.values())
                QMessageBox.information(self, "Saved", "Item ITM-%04d added." % it.item_id)
            self._guard(run)

    def change_image(self) -> None:
        it = self._selected_item()
        if not it:
            return
        path, _ = QFileDialog.getOpenFileName(self, "Select photo", "", "Images (*.jpg *.jpeg *.png)")
        if path:
            self._guard(lambda: self.svc.replace_image(self.user, it.item_id, path))

    def delete_item(self) -> None:
        it = self._selected_item()
        if it and QMessageBox.question(self, "Confirm delete",
                                       "Delete '%s' permanently?" % it.name) == QMessageBox.StandardButton.Yes:
            self._guard(lambda: self.svc.delete_item(self.user, it.item_id))

    def return_item(self) -> None:
        r = self.loans.currentRow()
        if r < 0:
            warn(self, "Select a loan first.")
            return
        loan_id = int(self.loans.item(r, 0).text())
        cond, ok = QInputDialog.getItem(self, "Return", "Condition of returned item:", RETURN_CONDITIONS, 0, False)
        if not ok:
            return
        if cond == "Lost" and QMessageBox.question(
                self, "Confirm", "Mark as LOST? This reduces the inventory quantity.") != QMessageBox.StandardButton.Yes:
            return

        def run():
            promoted = self.svc.return_loan(self.user, loan_id, cond)
            msg = "Return recorded."
            if promoted:
                msg += "\nNext in the waitlist (%s) was assigned the item." % promoted.borrower_name
            QMessageBox.information(self, "Returned", msg)
        self._guard(run)

    def undo_return(self) -> None:
        def run():
            QMessageBox.information(self, "Undo", self.svc.undo_last_return(self.user))
        self._guard(run)

    # ------------------------------------------------------------ reports / backup
    def _save_path(self, title: str, default: str, flt: str) -> str:
        path, _ = QFileDialog.getSaveFileName(self, title, default, flt)
        return path

    def export_inventory(self) -> None:
        p = self._save_path("Export inventory", "inventory.csv", "CSV (*.csv)")
        if p:
            self._guard(lambda: QMessageBox.information(
                self, "Exported", "%d items exported." % self.svc.export_inventory_csv(self.user, p)))

    def export_history(self) -> None:
        keys = ["borrowed_date", "due_date", "borrower_name", "item_id", "status"]
        key, ok = QInputDialog.getItem(self, "Sort history by", "Sort key:", keys, 0, False)
        p = self._save_path("Export history", "borrowing_history.csv", "CSV (*.csv)") if ok else ""
        if p:
            self._guard(lambda: QMessageBox.information(
                self, "Exported", "%d loan records exported." % self.svc.export_history_csv(self.user, p, key)))

    def change_password(self) -> None:
        """Prompt for old/new password and update the account."""
        old, ok = QInputDialog.getText(self, "Change password", "Current password:", QLineEdit.Password)
        if not ok:
            return
        new, ok = QInputDialog.getText(self, "Change password", "New password (min 6):", QLineEdit.Password)
        if ok:
            self._guard(lambda: (self.auth.change_password(self.user, old, new),
                                 QMessageBox.information(self, "Password", "Password changed.")))

    def backup(self) -> None:
        p = self._save_path("Backup", str(Path(self.svc.paths.backups) / "EngInventory_backup.zip"), "Zip (*.zip)")
        if p:
            self._guard(lambda: (backup_service.create_backup(self.svc.paths, self.db.conn, p),
                                 QMessageBox.information(self, "Backup", "Backup saved.")))

    def restore(self) -> None:
        p, _ = QFileDialog.getOpenFileName(self, "Choose backup", str(self.svc.paths.backups), "Zip (*.zip)")
        if not p or QMessageBox.question(
                self, "Confirm restore", "This replaces ALL current data. Continue?") != QMessageBox.StandardButton.Yes:
            return
        try:
            backup_service.validate_backup(p)   # validate BEFORE touching anything
        except ValidationError as e:
            warn(self, str(e))
            return
        self.db.close()
        backup_service.restore_backup(self.svc.paths, p)
        QMessageBox.information(self, "Restore complete", "Data restored. The application will now close; please start it again.")
        QApplication.quit()
