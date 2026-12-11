"""Dialogs: login/register, borrow, add-item form, item detail."""
from pathlib import Path

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QComboBox, QDateEdit, QDialog, QDialogButtonBox, QFileDialog,
                               QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
                               QPushButton, QSpinBox, QTextEdit, QVBoxLayout)

from src.models.models import CONDITIONS, ROLES, ValidationError


def warn(parent, text: str) -> None:
    QMessageBox.warning(parent, "Please check your input", text)


def qdate_text(d: QDate) -> str:
    return d.toString("yyyy-MM-dd")


class RegisterDialog(QDialog):
    def __init__(self, auth, parent=None) -> None:
        super().__init__(parent)
        self.auth = auth
        self.setWindowTitle("Register (Student / Faculty)")
        form = QFormLayout(self)
        self.username, self.password = QLineEdit(), QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.full_name, self.id_number = QLineEdit(), QLineEdit()
        self.role = QComboBox()
        self.role.addItems(ROLES)
        for label, w in (("Username", self.username), ("Password (min 6)", self.password),
                         ("Full name", self.full_name), ("ID number", self.id_number),
                         ("Role", self.role)):
            form.addRow(label, w)
        box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        box.accepted.connect(self._ok)
        box.rejected.connect(self.reject)
        form.addRow(box)

    def _ok(self) -> None:
        try:
            self.auth.create_user(self.username.text(), self.password.text(), self.full_name.text(),
                                  self.id_number.text(), self.role.currentText())
        except ValidationError as e:
            warn(self, str(e))
            return
        QMessageBox.information(self, "Registered", "Account created. You can now log in.")
        self.accept()


class LoginDialog(QDialog):
    def __init__(self, auth, parent=None) -> None:
        super().__init__(parent)
        self.auth, self.user = auth, None
        self.setWindowTitle("Engineering Equipment Inventory - Login")
        form = QFormLayout(self)
        self.username, self.password = QLineEdit(), QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        form.addRow("Username", self.username)
        form.addRow("Password", self.password)
        row = QHBoxLayout()
        login, reg = QPushButton("Login"), QPushButton("Register")
        login.setDefault(True)
        login.clicked.connect(self._login)
        reg.clicked.connect(lambda: RegisterDialog(self.auth, self).exec())
        row.addWidget(login)
        row.addWidget(reg)
        form.addRow(row)

    def _login(self) -> None:
        user = self.auth.login(self.username.text(), self.password.text())
        if user is None:
            warn(self, "Invalid username or password.")
            return
        self.user = user
        self.accept()


class BorrowDialog(QDialog):
    def __init__(self, item, user, today: QDate, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Borrow: " + item.name)
        form = QFormLayout(self)
        status = "%d available" % item.available if item.available else "none available - you will be added to the waitlist"
        form.addRow(QLabel("<b>%s</b> (%s)" % (item.name, status)))
        self.bid = QLineEdit(user.id_number if not user.is_admin else "")
        self.name = QLineEdit(user.full_name if not user.is_admin else "")
        self.role = QComboBox()
        self.role.addItems(ROLES)
        if user.role in ROLES:
            self.role.setCurrentText(user.role)
        if not user.is_admin:
            self.bid.setReadOnly(True)
            self.name.setReadOnly(True)
            self.role.setEnabled(False)
        self.purpose = QLineEdit()
        self.due = QDateEdit(today.addDays(7))
        self.due.setCalendarPopup(True)
        self.due.setMinimumDate(today)
        self.due.setDisplayFormat("yyyy-MM-dd")
        for label, w in (("ID number", self.bid), ("Name", self.name), ("Role", self.role),
                         ("Purpose", self.purpose), ("Due date", self.due)):
            form.addRow(label, w)
        box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        form.addRow(box)

    def values(self) -> tuple:
        return (self.bid.text(), self.name.text(), self.role.currentText(),
                self.purpose.text(), qdate_text(self.due.date()))
      

class ItemFormDialog(QDialog):
    """F1 + F2: add item with specifications and a real image (JPG/PNG, <= 2 MB)."""

    def __init__(self, today: QDate, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Add Equipment")
        self.image_path = ""
        form = QFormLayout(self)
        form.addRow("Item ID", QLabel("(assigned automatically)"))
        self.f = {k: QLineEdit() for k in ("name", "category", "manufacturer", "model",
                                           "serial_no", "location")}
        self.qty = QSpinBox()
        self.qty.setRange(1, 9999)
        self.cond = QComboBox()
        self.cond.addItems(CONDITIONS)
        self.cond.setCurrentText("Good")
        self.acquired = QDateEdit(today)
        self.acquired.setCalendarPopup(True)
        self.acquired.setMaximumDate(today)
        self.acquired.setDisplayFormat("yyyy-MM-dd")
        for label, w in (("Name *", self.f["name"]), ("Category *", self.f["category"]),
                         ("Manufacturer *", self.f["manufacturer"]), ("Model *", self.f["model"]),
                         ("Serial No. *", self.f["serial_no"]), ("Quantity *", self.qty),
                         ("Condition *", self.cond), ("Storage Location *", self.f["location"]),
                         ("Date Acquired *", self.acquired)):
            form.addRow(label, w)
        self.preview = QLabel("No image selected")
        self.preview.setFixedSize(200, 150)
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setStyleSheet("border:1px solid gray")
        pick = QPushButton("Choose image (JPG/PNG, max 2 MB)...")
        pick.clicked.connect(self._pick)
        form.addRow(pick, self.preview)
        box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        form.addRow(box)

    def _pick(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select equipment photo", "",
                                              "Images (*.jpg *.jpeg *.png)")
        if path:
            self.image_path = path
            pm = QPixmap(path)
            self.preview.setPixmap(pm.scaled(200, 150, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def values(self) -> dict:
        v = {k: w.text() for k, w in self.f.items()}
        v.update(quantity=str(self.qty.value()), condition=self.cond.currentText(),
                 date_acquired=qdate_text(self.acquired.date()), image_path=self.image_path or None)
        return v


class DetailDialog(QDialog):
    def __init__(self, item, svc, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(item.name)
        lay = QHBoxLayout(self)
        pic = QLabel("No image")
        pic.setFixedSize(320, 240)
        pic.setAlignment(Qt.AlignCenter)
        if item.image_file:
            pm = QPixmap(str(Path(svc.paths.images) / item.image_file))
            if not pm.isNull():
                pic.setPixmap(pm.scaled(320, 240, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        lay.addWidget(pic)
        wl = svc.waitlist_for(item.item_id)
        text = QTextEdit()
        text.setReadOnly(True)
        text.setHtml(
            "<h3>%s</h3><table>"
            "<tr><td>Item ID:</td><td>ITM-%04d</td></tr><tr><td>Category:</td><td>%s</td></tr>"
            "<tr><td>Manufacturer:</td><td>%s</td></tr><tr><td>Model:</td><td>%s</td></tr>"
            "<tr><td>Serial No.:</td><td>%s</td></tr><tr><td>Quantity:</td><td>%d (available %d)</td></tr>"
            "<tr><td>Condition:</td><td>%s</td></tr><tr><td>Location:</td><td>%s</td></tr>"
            "<tr><td>Acquired:</td><td>%s</td></tr><tr><td>Waitlist:</td><td>%d waiting</td></tr></table>"
            % (item.name, item.item_id, item.category, item.manufacturer, item.model, item.serial_no,
               item.quantity, item.available, item.condition, item.location, item.date_acquired, len(wl)))
        text.setMinimumWidth(300)
        lay.addWidget(text)
