"""Plain data records and shared constants."""
from dataclasses import dataclass
from typing import Optional

CONDITIONS = ["New", "Good", "Fair", "Damaged"]
RETURN_CONDITIONS = ["Good", "Damaged", "Lost"]
ROLES = ["Student", "Faculty"]


class ValidationError(Exception):
    """User-facing input/permission error with an explicit message."""


@dataclass
class Item:
    item_id: int
    name: str
    category: str
    manufacturer: str
    model: str
    serial_no: str
    quantity: int
    available: int
    condition: str
    location: str
    date_acquired: str
    image_file: Optional[str] = None


@dataclass
class Loan:
    loan_id: int
    item_id: int
    borrower_id: str
    borrower_name: str
    role: str
    purpose: str
    borrowed_date: str
    due_date: str
    return_date: Optional[str] = None
    return_condition: Optional[str] = None
    status: str = "active"


@dataclass
class WaitEntry:
    wait_id: int
    item_id: int
    borrower_id: str
    borrower_name: str
    role: str
    purpose: str
    due_date: str
    requested_on: str


@dataclass
class User:
    user_id: int
    username: str
    full_name: str
    id_number: str
    role: str

    @property
    def is_admin(self) -> bool:
        return self.role == "Admin"
