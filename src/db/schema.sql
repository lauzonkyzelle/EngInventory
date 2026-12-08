CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    id_number TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('Admin','Student','Faculty')),
    salt TEXT NOT NULL,
    pw_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS items (
    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    manufacturer TEXT NOT NULL,
    model TEXT NOT NULL,
    serial_no TEXT NOT NULL UNIQUE,
    quantity INTEGER NOT NULL CHECK (quantity >= 0),
    available INTEGER NOT NULL CHECK (available >= 0),
    condition TEXT NOT NULL,
    location TEXT NOT NULL,
    date_acquired TEXT NOT NULL,
    image_file TEXT
);
CREATE TABLE IF NOT EXISTS loans (
    loan_id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL,
    borrower_id TEXT NOT NULL,
    borrower_name TEXT NOT NULL,
    role TEXT NOT NULL,
    purpose TEXT NOT NULL,
    borrowed_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    return_date TEXT,
    return_condition TEXT,
    status TEXT NOT NULL DEFAULT 'active'
);
CREATE TABLE IF NOT EXISTS waitlist (
    wait_id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL,
    borrower_id TEXT NOT NULL,
    borrower_name TEXT NOT NULL,
    role TEXT NOT NULL,
    purpose TEXT NOT NULL,
    due_date TEXT NOT NULL,
    requested_on TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'waiting'
);
CREATE INDEX IF NOT EXISTS idx_loans_status ON loans(status);
CREATE INDEX IF NOT EXISTS idx_loans_item ON loans(item_id);
CREATE INDEX IF NOT EXISTS idx_wait_item ON waitlist(item_id, status);
