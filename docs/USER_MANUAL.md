# EngInventory — User Manual

## Install
1. Run `EngInventory_Setup_1.0.0.exe` (click *More info → Run anyway* if SmartScreen appears; the build is unsigned).
2. Accept the default folder `C:\Program Files\EngInventory`. Tick the optional desktop icon and *Launch EngInventory*.
3. No Python or internet is needed. Data is stored in `%LOCALAPPDATA%\EngInventory\`.

## Log in
Demo accounts (change them via **File → Change Password**): `admin / Admin@123`, `student1 / Student@123`, `faculty1 / Faculty@123`.
New students/faculty: **Register** on the login window (ID numbers must be unique).

## Add an item with a photo (Admin)
1. *Browse & Borrow* tab → **Add Item**.
2. Fill Name, Category, Manufacturer, Model, Serial No., Quantity, Condition, Storage Location, Date Acquired (YYYY-MM-DD).
3. **Choose image…** → pick a JPG/PNG up to 2 MB → **Save**. The photo and thumbnail appear in the list and the Details window. Duplicate serial numbers are rejected.

## Search and browse
Type in the search box: name prefix, or an exact Item ID (`ITM-0005` or `5`). Use the category filter and the sort selector (A–Z / by category). Up to 200 rows are drawn; keep typing to narrow results.

## Borrow / waitlist
Select an item → **Borrow / Join Waitlist** → enter ID number, name, role, purpose and due date. If none are available you join the first-come-first-served waitlist; the *Waitlist Board* tab shows who is next. Students/faculty can only borrow under their own ID.

## Return and undo
*Loans & Return* tab → select the loan → **Return** → choose Good / Damaged / Lost. The first person on the waitlist is assigned the unit automatically. **Edit → Undo Last Return** (Ctrl+Z) reverses the most recent return.

## Overdue
The *Overdue* tab (and a pop-up at launch) lists overdue loans, most overdue first.

## Reports, backup, restore (Admin)
**File → Export Inventory / Borrowing History (CSV)**; **File → Backup…** writes a zip of the database and images; **File → Restore…** replaces all data from a backup (the file is validated first; the app then closes and must be restarted).

## Uninstall
Windows *Settings → Apps → EngInventory → Uninstall*. Your data in `%LOCALAPPDATA%\EngInventory\` is kept; delete it manually for a full reset.
