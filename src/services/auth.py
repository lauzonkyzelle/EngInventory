"""Authentication with PBKDF2-HMAC-SHA256 salted hashes (no plain text)."""
import hashlib
import hmac
import logging
import os
from typing import Optional

from src.db.db_manager import Database
from src.models.models import ROLES, User, ValidationError

log = logging.getLogger("auth")
ITERATIONS = 200_000


def hash_password(password: str, salt: bytes) -> str:
    """PBKDF2-HMAC-SHA256 hex digest of password. O(iterations)."""
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS).hex()


class AuthService:
    """Account creation, login and password change."""

    def __init__(self, db: Database) -> None:
        """Bind to a Database. O(1)."""
        self.db = db

    def create_user(self, username: str, password: str, full_name: str,
                    id_number: str, role: str) -> User:
        """Validate and create an account (hashed password). O(iterations)."""
        username, full_name, id_number = username.strip(), full_name.strip(), id_number.strip()
        if not username or not full_name or not id_number:
            raise ValidationError("Username, full name and ID number are required.")
        if role not in ROLES + ["Admin"]:
            raise ValidationError("Invalid role.")
        if len(password) < 6:
            raise ValidationError("Password must be at least 6 characters.")
        if self.db.query("SELECT 1 FROM users WHERE lower(username)=lower(?)", (username,)):
            raise ValidationError("Username already exists.")
        if self.db.query("SELECT 1 FROM users WHERE lower(id_number)=lower(?)", (id_number,)):
            raise ValidationError("That ID number is already registered to another account.")
        salt = os.urandom(16)
        uid = self.db.execute(
            "INSERT INTO users(username,full_name,id_number,role,salt,pw_hash) VALUES(?,?,?,?,?,?)",
            (username, full_name, id_number, role, salt.hex(), hash_password(password, salt)))
        log.info("REGISTER user=%s role=%s", username, role)
        return User(uid, username, full_name, id_number, role)

    def login(self, username: str, password: str) -> Optional[User]:
        """Return the User on success, else None. O(iterations)."""
        rows = self.db.query("SELECT * FROM users WHERE lower(username)=lower(?)", (username.strip(),))
        if not rows:
            return None
        r = rows[0]
        calc = hash_password(password, bytes.fromhex(r["salt"]))
        if not hmac.compare_digest(calc, r["pw_hash"]):
            log.warning("LOGIN_FAILED user=%s", username)
            return None
        log.info("LOGIN user=%s", r["username"])
        return User(r["user_id"], r["username"], r["full_name"], r["id_number"], r["role"])

    def change_password(self, user: User, old_password: str, new_password: str) -> None:
        """Change a user's password after verifying the old one. O(iterations)."""
        if len(new_password) < 6:
            raise ValidationError("New password must be at least 6 characters.")
        if new_password == old_password:
            raise ValidationError("New password must differ from the old one.")
        if self.login(user.username, old_password) is None:
            raise ValidationError("Current password is incorrect.")
        salt = os.urandom(16)
        self.db.execute("UPDATE users SET salt=?, pw_hash=? WHERE user_id=?",
                        (salt.hex(), hash_password(new_password, salt), user.user_id))
        log.info("PASSWORD_CHANGED user=%s", user.username)
