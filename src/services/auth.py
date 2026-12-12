"""Authentication using salted PBKDF2-HMAC-SHA256 password hashes."""

import hashlib
import hmac
import logging
import os
from typing import Optional

from src.db.db_manager import Database
from src.models.models import ROLES, User, ValidationError


log = logging.getLogger("auth")

ITERATIONS = 200_000
SALT_LENGTH = 16
MIN_PASSWORD_LENGTH = 6
VALID_ROLES = ROLES + ["Admin"]


def hash_password(password: str, salt: bytes) -> str:
    """
    Generate a PBKDF2-HMAC-SHA256 password hash.

    Args:
        password: Plain-text password supplied during authentication.
        salt: Random salt generated for the account.

    Returns:
        str: Hexadecimal representation of the password hash.

    Complexity:
        O(iterations).
    """
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        ITERATIONS,
    ).hex()


class AuthService:
    """Manage account creation, login, and password changes."""

    def __init__(self, db: Database) -> None:
        """
        Initialize the authentication service.

        Args:
            db: Active database manager.

        Complexity:
            O(1).
        """
        self.db = db

    def create_user(
        self,
        username: str,
        password: str,
        full_name: str,
        id_number: str,
        role: str,
    ) -> User:
        """
        Validate and register a new user account.

        Passwords are stored as salted PBKDF2 hashes.

        Args:
            username: Account username.
            password: Account password.
            full_name: User's complete name.
            id_number: Unique institutional ID number.
            role: Account role.

        Returns:
            User: Newly created user account.

        Raises:
            ValidationError: If account information is invalid
                or the username/ID number is already registered.

        Complexity:
            O(iterations) for password hashing, plus database queries.
        """
        username = username.strip()
        full_name = full_name.strip()
        id_number = id_number.strip()

        if not username or not full_name or not id_number:
            raise ValidationError(
                "Username, full name and ID number are required."
            )

        if role not in VALID_ROLES:
            raise ValidationError("Invalid role.")

        if not isinstance(password, str):
            raise ValidationError("Invalid password.")

        if len(password) < MIN_PASSWORD_LENGTH:
            raise ValidationError(
                "Password must be at least 6 characters."
            )

        existing_username = self.db.query(
            "SELECT 1 FROM users "
            "WHERE lower(username)=lower(?)",
            (username,),
        )

        if existing_username:
            raise ValidationError(
                "Username already exists."
            )

        existing_id = self.db.query(
            "SELECT 1 FROM users "
            "WHERE lower(id_number)=lower(?)",
            (id_number,),
        )

        if existing_id:
            raise ValidationError(
                "That ID number is already registered "
                "to another account."
            )

        salt = os.urandom(SALT_LENGTH)

        password_hash = hash_password(
            password,
            salt,
        )

        user_id = self.db.execute(
            "INSERT INTO users("
            "username, full_name, id_number, role, salt, pw_hash"
            ") VALUES(?, ?, ?, ?, ?, ?)",
            (
                username,
                full_name,
                id_number,
                role,
                salt.hex(),
                password_hash,
            ),
        )

        log.info(
            "REGISTER user=%s role=%s",
            username,
            role,
        )

        return User(
            user_id,
            username,
            full_name,
            id_number,
            role,
        )

    def login(
        self,
        username: str,
        password: str,
    ) -> Optional[User]:
        """
        Authenticate a user using their username and password.

        Returns:
            Optional[User]: Authenticated user if credentials
                are correct; otherwise None.

        Complexity:
            O(iterations) for password hashing, plus database lookup.
        """
        if not isinstance(username, str) or not isinstance(
            password,
            str,
        ):
            return None

        username = username.strip()

        rows = self.db.query(
            "SELECT * FROM users "
            "WHERE lower(username)=lower(?)",
            (username,),
        )

        if not rows:
            log.warning(
                "LOGIN_FAILED user=%s",
                username,
            )
            return None

        record = rows[0]

        try:
            salt = bytes.fromhex(record["salt"])

            calculated_hash = hash_password(
                password,
                salt,
            )

        except (ValueError, TypeError, KeyError):
            log.error(
                "LOGIN_FAILED_INVALID_CREDENTIAL_DATA user=%s",
                username,
            )
            return None

        if not hmac.compare_digest(
            calculated_hash,
            record["pw_hash"],
        ):
            log.warning(
                "LOGIN_FAILED user=%s",
                username,
            )
            return None

        log.info(
            "LOGIN user=%s",
            record["username"],
        )

        return User(
            record["user_id"],
            record["username"],
            record["full_name"],
            record["id_number"],
            record["role"],
        )

    def change_password(
        self,
        user: User,
        old_password: str,
        new_password: str,
    ) -> None:
        """
        Change a user's password after verifying the old password.

        Args:
            user: Authenticated user requesting the change.
            old_password: Current account password.
            new_password: Replacement account password.

        Raises:
            ValidationError: If the new password is invalid
                or the current password is incorrect.

        Complexity:
            O(iterations) for password hashing.
        """
        if not isinstance(new_password, str):
            raise ValidationError("Invalid new password.")

        if len(new_password) < MIN_PASSWORD_LENGTH:
            raise ValidationError(
                "New password must be at least 6 characters."
            )

        if new_password == old_password:
            raise ValidationError(
                "New password must differ from the old one."
            )

        if self.login(user.username, old_password) is None:
            raise ValidationError(
                "Current password is incorrect."
            )

        salt = os.urandom(SALT_LENGTH)

        password_hash = hash_password(
            new_password,
            salt,
        )

        self.db.execute(
            "UPDATE users SET salt=?, pw_hash=? "
            "WHERE user_id=?",
            (
                salt.hex(),
                password_hash,
                user.user_id,
            ),
        )

        log.info(
            "PASSWORD_CHANGED user=%s",
            user.username,
        )