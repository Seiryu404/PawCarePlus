"""SQLite database and backward-compatible schema migrations for PawCare+."""
from pathlib import Path
import sqlite3

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS owners (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT NOT NULL UNIQUE,
 phone TEXT DEFAULT '', email TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS pets (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 owner_id INTEGER NOT NULL REFERENCES owners(id),
 name TEXT NOT NULL, kind TEXT NOT NULL, size TEXT NOT NULL,
 age INTEGER NOT NULL DEFAULT 0 CHECK(age >= 0),
 breed TEXT DEFAULT '', weight REAL DEFAULT 0,
 notes TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 username TEXT NOT NULL UNIQUE COLLATE NOCASE,
 password_hash TEXT NOT NULL,
 password_salt TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('owner','customer','doctor')),
 owner_id INTEGER REFERENCES owners(id),
 doctor_id INTEGER UNIQUE REFERENCES doctors(id),
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS doctors (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT NOT NULL, specialty TEXT DEFAULT 'Umum', phone TEXT DEFAULT '',
 work_start TEXT NOT NULL DEFAULT '08:00', work_end TEXT NOT NULL DEFAULT '17:00',
 active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS services (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT NOT NULL UNIQUE, category TEXT DEFAULT 'Klinik',
 price REAL NOT NULL DEFAULT 0 CHECK(price >= 0),
 duration INTEGER NOT NULL DEFAULT 30 CHECK(duration > 0), active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS appointments (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 pet_id INTEGER NOT NULL REFERENCES pets(id),
 doctor_id INTEGER NOT NULL REFERENCES doctors(id),
 service_id INTEGER NOT NULL REFERENCES services(id),
 scheduled_at TEXT NOT NULL, duration INTEGER NOT NULL DEFAULT 30,
 priority TEXT NOT NULL DEFAULT 'Normal', status TEXT NOT NULL DEFAULT 'Terjadwal',
 notes TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS queue (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 pet_id INTEGER NOT NULL REFERENCES pets(id),
 doctor TEXT NOT NULL, priority TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'Menunggu',
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 appointment_id INTEGER REFERENCES appointments(id)
);
CREATE TABLE IF NOT EXISTS medical_records (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 pet_id INTEGER NOT NULL REFERENCES pets(id),
 appointment_id INTEGER REFERENCES appointments(id),
 doctor_name TEXT DEFAULT '', visit_date TEXT NOT NULL,
 complaint TEXT DEFAULT '', diagnosis TEXT DEFAULT '',
 treatment TEXT DEFAULT '', medication TEXT DEFAULT '', notes TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS vaccinations (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 pet_id INTEGER NOT NULL REFERENCES pets(id),
 vaccine_name TEXT NOT NULL, due_date TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'Terjadwal', notes TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS kennels (
 code TEXT PRIMARY KEY, allowed_size TEXT NOT NULL,
 allowed_kind TEXT NOT NULL, capacity INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS boarding (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 pet_id INTEGER NOT NULL REFERENCES pets(id),
 start_date TEXT NOT NULL, end_date TEXT NOT NULL,
 kennel_code TEXT NOT NULL REFERENCES kennels(code),
 status TEXT NOT NULL DEFAULT 'Dipesan', price REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS medicine (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT NOT NULL UNIQUE, category TEXT DEFAULT 'Obat',
 unit TEXT DEFAULT 'pcs', min_stock INTEGER NOT NULL DEFAULT 5, unit_price REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS medicine_batches (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 medicine_id INTEGER NOT NULL REFERENCES medicine(id),
 batch_code TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity >= 0),
 expiry_date TEXT NOT NULL, UNIQUE(medicine_id, batch_code)
);
CREATE TABLE IF NOT EXISTS usage_log (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 medicine_id INTEGER NOT NULL REFERENCES medicine(id),
 batch_id INTEGER REFERENCES medicine_batches(id),
 quantity INTEGER NOT NULL CHECK(quantity > 0),
 used_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, purpose TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS restock_decisions (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 medicine_id INTEGER NOT NULL REFERENCES medicine(id),
 suggested_quantity INTEGER NOT NULL,
 approved_quantity INTEGER,
 status TEXT NOT NULL DEFAULT 'Menunggu',
 reason TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 reviewed_at TEXT
);
CREATE TABLE IF NOT EXISTS transactions (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 pet_id INTEGER REFERENCES pets(id), owner_id INTEGER REFERENCES owners(id),
 transaction_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 subtotal REAL NOT NULL DEFAULT 0, discount REAL NOT NULL DEFAULT 0,
 total REAL NOT NULL DEFAULT 0, payment_method TEXT DEFAULT 'Tunai',
 status TEXT NOT NULL DEFAULT 'Belum Dibayar', notes TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS transaction_items (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 transaction_id INTEGER NOT NULL REFERENCES transactions(id) ON DELETE CASCADE,
 item_type TEXT NOT NULL, item_name TEXT NOT NULL,
 quantity REAL NOT NULL DEFAULT 1, unit_price REAL NOT NULL DEFAULT 0,
 line_total REAL NOT NULL DEFAULT 0
);
"""


class Database:
    """Owns the SQLite connection, schema creation, and legacy migrations."""
    def __init__(self, path=None):
        self.path = path or str(Path(__file__).resolve().parent.parent / "pawcare.db")
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)
        self._migrate_legacy_columns()
        self._seed_defaults()
        self._seed_accounts()
        self.conn.commit()

    def _columns(self, table):
        return {row[1] for row in self.conn.execute(f"PRAGMA table_info({table})")}

    def _ensure_column(self, table, name, declaration):
        if name not in self._columns(table):
            self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {declaration}")

    def _migrate_legacy_columns(self):
        # The earlier class project ZIP used smaller versions of these tables.
        for name, declaration in {
            "phone": "TEXT DEFAULT ''", "email": "TEXT DEFAULT ''"
        }.items():
            self._ensure_column("owners", name, declaration)
        for name, declaration in {
            "breed": "TEXT DEFAULT ''", "weight": "REAL DEFAULT 0", "notes": "TEXT DEFAULT ''"
        }.items():
            self._ensure_column("pets", name, declaration)
        self._migrate_user_roles()
        self._ensure_column("doctors", "work_start", "TEXT NOT NULL DEFAULT '08:00'")
        self._ensure_column("doctors", "work_end", "TEXT NOT NULL DEFAULT '17:00'")
        self._ensure_column("queue", "appointment_id", "INTEGER REFERENCES appointments(id)")
        self._ensure_column("usage_log", "batch_id", "INTEGER REFERENCES medicine_batches(id)")
        self._ensure_column("usage_log", "purpose", "TEXT DEFAULT ''")
        self._ensure_column("boarding", "price", "REAL NOT NULL DEFAULT 0")
        self._ensure_column("kennels", "capacity", "INTEGER NOT NULL DEFAULT 1")
        # Connect a customer invoice to the appointment that generated it.
        # A partial unique index enforces at most one invoice per appointment.
        self._ensure_column("transactions", "appointment_id", "INTEGER REFERENCES appointments(id)")
        self.conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_transactions_appointment_unique "
                          "ON transactions(appointment_id) WHERE appointment_id IS NOT NULL")
        for name, declaration in {
            "category": "TEXT DEFAULT 'Obat'", "unit": "TEXT DEFAULT 'pcs'",
            "min_stock": "INTEGER NOT NULL DEFAULT 5", "unit_price": "REAL NOT NULL DEFAULT 0"
        }.items():
            self._ensure_column("medicine", name, declaration)

    def _migrate_user_roles(self):
        """Allow doctor accounts while preserving existing owner/customer logins."""
        row = self.conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='users'"
        ).fetchone()
        table_sql = (row[0] or "") if row else ""
        columns = self._columns("users")
        if "'doctor'" not in table_sql:
            # SQLite cannot alter a CHECK constraint, so rebuild this small table.
            self.conn.execute("PRAGMA foreign_keys = OFF")
            self.conn.execute("""CREATE TABLE users_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('owner','customer','doctor')),
                owner_id INTEGER REFERENCES owners(id),
                doctor_id INTEGER UNIQUE REFERENCES doctors(id),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            doctor_expr = "doctor_id" if "doctor_id" in columns else "NULL"
            self.conn.execute(f"""INSERT INTO users_new
                (id,username,password_hash,password_salt,role,owner_id,doctor_id,created_at)
                SELECT id,username,password_hash,password_salt,role,owner_id,{doctor_expr},created_at FROM users""")
            self.conn.execute("DROP TABLE users")
            self.conn.execute("ALTER TABLE users_new RENAME TO users")
            self.conn.commit()
            self.conn.execute("PRAGMA foreign_keys = ON")
        elif "doctor_id" not in columns:
            self._ensure_column("users", "doctor_id", "INTEGER REFERENCES doctors(id)")

    def _seed_defaults(self):
        kennels = [
            ("K-01", "Kecil", "Kucing", 1), ("K-02", "Sedang", "Kucing", 1),
            ("A-01", "Sedang", "Anjing", 1), ("A-02", "Besar", "Anjing", 1),
            ("R-01", "Kecil", "Kelinci", 1),
        ]
        self.conn.executemany(
            "INSERT OR IGNORE INTO kennels(code,allowed_size,allowed_kind,capacity) VALUES(?,?,?,?)", kennels
        )
        services = [
            ("Konsultasi", "Klinik", 75000, 30),
            ("Pemeriksaan Kesehatan", "Klinik", 60000, 30),
            ("Vaksinasi", "Medis", 125000, 20),
            ("Grooming", "Perawatan", 90000, 60),
        ]
        self.conn.executemany(
            "INSERT OR IGNORE INTO services(name,category,price,duration) VALUES(?,?,?,?)", services
        )
        # Keep the customer appointment flow usable on a fresh/demo database.
        # Owner can later create a login account for this doctor from the appointment page.
        if not self.conn.execute("SELECT 1 FROM doctors LIMIT 1").fetchone():
            self.conn.execute("""INSERT INTO doctors(name,specialty,phone,work_start,work_end)
                VALUES('dr. Ani Pratama','Umum','','08:00','17:00')""")

    def _seed_accounts(self):
        """Create a first clinic-owner login on fresh databases."""
        import hashlib, secrets
        exists = self.conn.execute("SELECT id FROM users WHERE role='owner' LIMIT 1").fetchone()
        if not exists:
            salt = secrets.token_hex(16)
            digest = hashlib.pbkdf2_hmac("sha256", b"12345678", salt.encode(), 240000).hex()
            self.conn.execute(
                "INSERT INTO users(username,password_hash,password_salt,role) VALUES(?,?,?,'owner')",
                ("admin", digest, salt),
            )

    def close(self):
        self.conn.close()
