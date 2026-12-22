"""Application/business layer. GUI code should call this class, not SQL directly."""
from datetime import date, datetime, timedelta
import hashlib
import hmac
import secrets
from .algorithms import sort_queue, allocate_kennel, fefo, restock, time_ranges_overlap


class Service:
    def __init__(self, db):
        self.db, self.c = db, db.conn

    @staticmethod
    def _required(value, label):
        if value is None or not str(value).strip():
            raise ValueError(f"{label} wajib diisi.")
        return str(value).strip()

    @staticmethod
    def _iso_date(value, label="Tanggal"):
        try: return date.fromisoformat(str(value).strip()).isoformat()
        except ValueError: raise ValueError(f"{label} harus berformat YYYY-MM-DD.")

    # Authentication and role management --------------------------------
    @staticmethod
    def _password_digest(password, salt):
        return hashlib.pbkdf2_hmac("sha256", str(password).encode("utf-8"),
                                   salt.encode("utf-8"), 240000).hex()

    def authenticate(self, username, password):
        username = self._required(username, "Username")
        row = self.c.execute(
            "SELECT id,username,password_hash,password_salt,role,owner_id,doctor_id FROM users WHERE username=? COLLATE NOCASE",
            (username,),
        ).fetchone()
        if not row:
            return None
        digest = self._password_digest(password, row["password_salt"])
        if not hmac.compare_digest(digest, row["password_hash"]):
            return None
        return {"id": row["id"], "username": row["username"],
                "role": row["role"], "owner_id": row["owner_id"],
                "doctor_id": row["doctor_id"]}

    def register_customer(self, username, password, full_name, phone="", email=""):
        username = self._required(username, "Username")
        full_name = self._required(full_name, "Nama lengkap")
        if len(username) < 4:
            raise ValueError("Username minimal 4 karakter.")
        if len(password) < 8:
            raise ValueError("Password minimal 8 karakter.")
        if self.c.execute("SELECT 1 FROM users WHERE username=? COLLATE NOCASE", (username,)).fetchone():
            raise ValueError("Username sudah digunakan. Silakan pilih username lain.")
        # Owners has a unique display name in the original project database.
        owner_name = full_name
        if self.c.execute("SELECT 1 FROM owners WHERE name=?", (owner_name,)).fetchone():
            owner_name = f"{full_name} ({username})"
        salt = secrets.token_hex(16)
        digest = self._password_digest(password, salt)
        try:
            self.c.execute("INSERT INTO owners(name,phone,email) VALUES(?,?,?)",
                           (owner_name, phone.strip(), email.strip()))
            owner_id = self.c.execute("SELECT last_insert_rowid()").fetchone()[0]
            self.c.execute("INSERT INTO users(username,password_hash,password_salt,role,owner_id) VALUES(?,?,?,'customer',?)",
                           (username, digest, salt, owner_id))
            self.c.commit()
        except Exception:
            self.c.rollback()
            raise
        return {"username": username, "owner_id": owner_id}

    def add_pet_for_owner(self, owner_id, name, kind, size, age, breed="", weight=0, notes=""):
        owner = self.c.execute("SELECT id FROM owners WHERE id=?", (int(owner_id),)).fetchone()
        if not owner:
            raise ValueError("Profil customer tidak ditemukan.")
        name = self._required(name, "Nama hewan")
        if int(age) < 0 or float(weight or 0) < 0:
            raise ValueError("Usia dan berat badan tidak boleh negatif.")
        self.c.execute("INSERT INTO pets(owner_id,name,kind,size,age,breed,weight,notes) VALUES(?,?,?,?,?,?,?,?)",
                       (int(owner_id), name, kind, size, int(age), breed, float(weight or 0), notes))
        pet_id = self.c.execute("SELECT last_insert_rowid()").fetchone()[0]
        self.c.commit()
        return pet_id

    def owner_profile(self, owner_id):
        row = self.c.execute("SELECT id,name,phone,email FROM owners WHERE id=?", (owner_id,)).fetchone()
        return dict(row) if row else None

    # Owners and pets -----------------------------------------------------
    def add_pet(self, owner, name, kind, size, age, breed="", weight=0, notes="", phone="", email=""):
        owner = self._required(owner, "Nama pemilik")
        name = self._required(name, "Nama hewan")
        if int(age) < 0 or float(weight or 0) < 0:
            raise ValueError("Usia dan berat badan tidak boleh negatif.")
        self.c.execute("INSERT OR IGNORE INTO owners(name,phone,email) VALUES(?,?,?)", (owner, phone, email))
        self.c.execute("UPDATE owners SET phone=CASE WHEN ?='' THEN phone ELSE ? END, email=CASE WHEN ?='' THEN email ELSE ? END WHERE name=?",
                       (phone, phone, email, email, owner))
        owner_id = self.c.execute("SELECT id FROM owners WHERE name=?", (owner,)).fetchone()[0]
        self.c.execute("INSERT INTO pets(owner_id,name,kind,size,age,breed,weight,notes) VALUES(?,?,?,?,?,?,?,?)",
                       (owner_id, name, kind, size, int(age), breed, float(weight or 0), notes))
        self.c.commit()
        return self.c.execute("SELECT last_insert_rowid()").fetchone()[0]

    def pets(self, owner_id=None):
        sql = """SELECT p.id,o.name owner,p.name pet,p.kind,p.breed,p.size,p.age,p.weight,p.notes,o.phone,o.email
            FROM pets p JOIN owners o ON o.id=p.owner_id"""
        params = ()
        if owner_id is not None:
            sql += " WHERE p.owner_id=?"; params = (int(owner_id),)
        sql += " ORDER BY p.id DESC"
        return [dict(r) for r in self.c.execute(sql, params)]

    def owners(self):
        return [dict(r) for r in self.c.execute("""SELECT o.id,o.name,o.phone,o.email,COUNT(p.id) pet_count
            FROM owners o LEFT JOIN pets p ON p.owner_id=o.id GROUP BY o.id ORDER BY o.name""")]

    def owner_detail(self, owner_id):
        row = self.c.execute("SELECT * FROM owners WHERE id=?", (owner_id,)).fetchone()
        return dict(row) if row else None

    def update_pet(self, pet_id, owner, name, kind, size, age, breed="", weight=0, notes="", phone="", email=""):
        owner = self._required(owner, "Nama pemilik")
        self.c.execute("INSERT OR IGNORE INTO owners(name,phone,email) VALUES(?,?,?)", (owner, phone, email))
        self.c.execute("UPDATE owners SET phone=CASE WHEN ?='' THEN phone ELSE ? END, email=CASE WHEN ?='' THEN email ELSE ? END WHERE name=?",
                       (phone, phone, email, email, owner))
        oid = self.c.execute("SELECT id FROM owners WHERE name=?", (owner,)).fetchone()[0]
        self.c.execute("UPDATE pets SET owner_id=?,name=?,kind=?,size=?,age=?,breed=?,weight=?,notes=? WHERE id=?",
                       (oid, self._required(name,"Nama hewan"), kind, size, int(age), breed, float(weight or 0), notes, pet_id))
        self.c.commit()

    # Doctors, service catalog, appointment and queue --------------------
    def add_doctor(self, name, specialty="Umum", phone="", work_start="08:00", work_end="17:00"):
        try:
            start=datetime.strptime(work_start,"%H:%M").time()
            end=datetime.strptime(work_end,"%H:%M").time()
        except ValueError: raise ValueError("Jam praktik harus berformat HH:MM.")
        if end <= start: raise ValueError("Jam selesai praktik harus setelah jam mulai.")
        self.c.execute("INSERT INTO doctors(name,specialty,phone,work_start,work_end) VALUES(?,?,?,?,?)",
                       (self._required(name,"Nama dokter"), specialty or "Umum", phone, work_start, work_end))
        doctor_id = self.c.execute("SELECT last_insert_rowid()").fetchone()[0]
        self.c.commit()
        return doctor_id

    def add_doctor_with_account(self, name, specialty, phone, work_start, work_end, username, password):
        """Create a doctor profile and its login atomically."""
        try:
            start = datetime.strptime(work_start, "%H:%M").time()
            end = datetime.strptime(work_end, "%H:%M").time()
        except ValueError:
            raise ValueError("Jam praktik harus berformat HH:MM.")
        if end <= start:
            raise ValueError("Jam selesai praktik harus setelah jam mulai.")
        name = self._required(name, "Nama dokter")
        username = self._required(username, "Username dokter")
        password = str(password or "")
        if len(username) < 4:
            raise ValueError("Username minimal 4 karakter.")
        if len(password) < 8:
            raise ValueError("Password akun dokter minimal 8 karakter.")
        if self.c.execute("SELECT 1 FROM users WHERE username=? COLLATE NOCASE", (username,)).fetchone():
            raise ValueError("Username sudah digunakan. Pilih username lain.")
        salt = secrets.token_hex(16)
        digest = self._password_digest(password, salt)
        try:
            self.c.execute("INSERT INTO doctors(name,specialty,phone,work_start,work_end) VALUES(?,?,?,?,?)",
                           (name, specialty or "Umum", phone, work_start, work_end))
            doctor_id = self.c.execute("SELECT last_insert_rowid()").fetchone()[0]
            self.c.execute("""INSERT INTO users(username,password_hash,password_salt,role,doctor_id)
                VALUES(?,?,?,'doctor',?)""", (username, digest, salt, doctor_id))
            self.c.commit()
        except Exception:
            self.c.rollback()
            raise
        return {"doctor_id": doctor_id, "username": username}

    def create_doctor_account(self, doctor_id, username, password):
        """Create one login account linked to an active doctor profile."""
        doctor_id = int(doctor_id)
        username = self._required(username, "Username dokter")
        password = str(password or "")
        if len(username) < 4:
            raise ValueError("Username minimal 4 karakter.")
        if len(password) < 8:
            raise ValueError("Password akun dokter minimal 8 karakter.")
        if not self.c.execute("SELECT 1 FROM doctors WHERE id=? AND active=1", (doctor_id,)).fetchone():
            raise ValueError("Profil dokter tidak ditemukan atau tidak aktif.")
        if self.c.execute("SELECT 1 FROM users WHERE doctor_id=?", (doctor_id,)).fetchone():
            raise ValueError("Dokter ini sudah memiliki akun login.")
        if self.c.execute("SELECT 1 FROM users WHERE username=? COLLATE NOCASE", (username,)).fetchone():
            raise ValueError("Username sudah digunakan. Pilih username lain.")
        salt = secrets.token_hex(16)
        digest = self._password_digest(password, salt)
        self.c.execute("""INSERT INTO users(username,password_hash,password_salt,role,doctor_id)
            VALUES(?,?,?,'doctor',?)""", (username, digest, salt, doctor_id))
        self.c.commit()
        return {"username": username, "doctor_id": doctor_id}

    def doctors(self):
        return [dict(r) for r in self.c.execute("""SELECT d.*,u.username login_username
            FROM doctors d LEFT JOIN users u ON u.doctor_id=d.id
            WHERE d.active=1 ORDER BY d.name""")]

    def services(self):
        return [dict(r) for r in self.c.execute("SELECT * FROM services WHERE active=1 ORDER BY category,name")]

    def add_service(self, name, category, price, duration):
        name = self._required(name, "Nama layanan")
        price, duration = float(price), int(duration)
        if price < 0 or duration <= 0:
            raise ValueError("Harga tidak boleh negatif dan durasi harus lebih dari nol.")
        self.c.execute("INSERT INTO services(name,category,price,duration) VALUES(?,?,?,?)",
                       (name, category or "Klinik", price, duration))
        self.c.commit()
        return self.c.execute("SELECT last_insert_rowid()").fetchone()[0]

    def update_service(self, service_id, name, category, price, duration):
        """Update katalog layanan. Harga baru berlaku untuk transaksi berikutnya."""
        name = self._required(name, "Nama layanan")
        price, duration = float(price), int(duration)
        if price < 0 or duration <= 0:
            raise ValueError("Harga tidak boleh negatif dan durasi harus lebih dari nol.")
        current = self.c.execute(
            "SELECT id FROM services WHERE id=? AND active=1", (int(service_id),)
        ).fetchone()
        if not current:
            raise ValueError("Layanan tidak ditemukan atau sudah dinonaktifkan.")
        duplicate = self.c.execute(
            "SELECT id FROM services WHERE name=? AND id<>?", (name, int(service_id))
        ).fetchone()
        if duplicate:
            raise ValueError("Nama layanan tersebut sudah digunakan.")
        self.c.execute(
            "UPDATE services SET name=?,category=?,price=?,duration=? WHERE id=? AND active=1",
            (name, category or "Klinik", price, duration, int(service_id)),
        )
        self.c.commit()

    def deactivate_service(self, service_id):
        """Hide a service from new bookings without breaking historical appointments."""
        cur = self.c.execute(
            "UPDATE services SET active=0 WHERE id=? AND active=1", (int(service_id),)
        )
        if cur.rowcount == 0:
            raise ValueError("Layanan tidak ditemukan atau sudah dinonaktifkan.")
        self.c.commit()

    def add_appointment(self, pet_id, doctor_id, service_id, scheduled_at, priority="Normal", duration=None, notes="", owner_id=None):
        try: start = datetime.fromisoformat(scheduled_at.strip())
        except ValueError: raise ValueError("Jadwal harus berformat YYYY-MM-DD HH:MM.")
        if priority not in ("Darurat", "Tinggi", "Normal", "Rendah"):
            raise ValueError("Prioritas pemeriksaan tidak valid.")
        pet_owner = self.c.execute("SELECT owner_id FROM pets WHERE id=?", (pet_id,)).fetchone()
        if not pet_owner:
            raise ValueError("Hewan tidak ditemukan.")
        if owner_id is not None and int(pet_owner[0]) != int(owner_id):
            raise ValueError("Anda hanya dapat membuat appointment untuk hewan milik akun sendiri.")
        svc = self.c.execute("SELECT duration FROM services WHERE id=? AND active=1", (service_id,)).fetchone()
        if not svc: raise ValueError("Layanan tidak ditemukan.")
        duration = int(duration or svc[0])
        if duration <= 0: raise ValueError("Durasi harus lebih dari nol.")
        doctor = self.c.execute("SELECT work_start,work_end FROM doctors WHERE id=? AND active=1", (doctor_id,)).fetchone()
        if not doctor: raise ValueError("Dokter tidak ditemukan atau tidak aktif.")
        end_time = (start + timedelta(minutes=duration)).strftime("%H:%M")
        if start.strftime("%H:%M") < doctor[0] or end_time > doctor[1]:
            raise ValueError(f"Di luar jam praktik dokter ({doctor[0]}–{doctor[1]}).")
        existing = self.c.execute("SELECT scheduled_at,duration FROM appointments WHERE doctor_id=? AND status NOT IN ('Dibatalkan','Selesai')",
                                  (doctor_id,)).fetchall()
        for row in existing:
            if time_ranges_overlap(start.isoformat(sep=" "), duration, row[0], row[1]):
                raise ValueError("Jadwal dokter bentrok dengan janji lain. Pilih waktu berbeda.")
        self.c.execute("INSERT INTO appointments(pet_id,doctor_id,service_id,scheduled_at,duration,priority,notes) VALUES(?,?,?,?,?,?,?)",
                       (pet_id, doctor_id, service_id, start.isoformat(sep=" "), duration, priority, notes))
        aid = self.c.execute("SELECT last_insert_rowid()").fetchone()[0]
        doctor = self.c.execute("SELECT name FROM doctors WHERE id=?", (doctor_id,)).fetchone()[0]
        self.c.execute("INSERT INTO queue(pet_id,doctor,priority,appointment_id) VALUES(?,?,?,?)", (pet_id, doctor, priority, aid))
        self.c.commit()
        return aid

    def appointments(self, owner_id=None, doctor_id=None):
        sql = """SELECT a.id,a.pet_id,p.name pet,p.kind pet_kind,o.name owner,d.id doctor_id,
            d.name doctor,d.specialty,s.id service_id,s.name service,s.price service_price,
            a.scheduled_at,a.duration,a.priority,a.status,a.notes,
            (SELECT t.id FROM transactions t WHERE t.appointment_id=a.id LIMIT 1) invoice_id
            FROM appointments a JOIN pets p ON p.id=a.pet_id JOIN owners o ON o.id=p.owner_id
            JOIN doctors d ON d.id=a.doctor_id JOIN services s ON s.id=a.service_id"""
        clauses, params = [], []
        if owner_id is not None:
            clauses.append("p.owner_id=?"); params.append(int(owner_id))
        if doctor_id is not None:
            clauses.append("a.doctor_id=?"); params.append(int(doctor_id))
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY a.scheduled_at DESC"
        return [dict(r) for r in self.c.execute(sql, tuple(params))]

    def doctor_appointments(self, doctor_id):
        return self.appointments(doctor_id=doctor_id)

    def update_doctor_appointment_status(self, doctor_id, appointment_id, status):
        row = self.c.execute("SELECT id FROM appointments WHERE id=? AND doctor_id=?",
                             (int(appointment_id), int(doctor_id))).fetchone()
        if not row:
            raise ValueError("Appointment ini bukan milik jadwal dokter yang sedang login.")
        self.update_appointment_status(appointment_id, status)

    def update_appointment_status(self, appointment_id, status):
        allowed = ("Terjadwal", "Selesai", "Dibatalkan", "Sedang Diperiksa")
        if status not in allowed: raise ValueError("Status janji temu tidak valid.")
        self.c.execute("UPDATE appointments SET status=? WHERE id=?", (status, appointment_id))
        qstatus = status if status in ("Selesai", "Dibatalkan", "Sedang Diperiksa") else "Menunggu"
        self.c.execute("UPDATE queue SET status=? WHERE appointment_id=?", (qstatus, appointment_id))
        self.c.commit()

    def queue(self):
        rows = self.c.execute("""SELECT q.id,p.name,q.doctor,q.priority,q.status,q.created_at,a.scheduled_at
            FROM queue q JOIN pets p ON p.id=q.pet_id LEFT JOIN appointments a ON a.id=q.appointment_id
            WHERE q.status='Menunggu'""").fetchall()
        return [dict(id=r[0], pet=r[1], doctor=r[2], priority=r[3], status=r[4], created_at=r[5], scheduled_at=r[6] or "-")
                for r in sort_queue(rows)]

    # Medical records and vaccination reminders -------------------------
    def add_medical_record(self, pet_id, doctor_name, visit_date, complaint="", diagnosis="", treatment="", medication="", notes="", next_vaccine="", vaccine_due="", medicine_id=None, medicine_qty=0, appointment_id=None, doctor_id=None):
        visit_date = self._iso_date(visit_date, "Tanggal kunjungan")
        if appointment_id is not None:
            appointment = self.c.execute("SELECT pet_id,doctor_id FROM appointments WHERE id=?", (int(appointment_id),)).fetchone()
            if not appointment or int(appointment["pet_id"]) != int(pet_id):
                raise ValueError("Appointment tidak cocok dengan hewan yang dipilih.")
            if doctor_id is not None and int(appointment["doctor_id"]) != int(doctor_id):
                raise ValueError("Dokter hanya dapat mencatat pemeriksaan pada appointment miliknya.")
        elif doctor_id is not None:
            raise ValueError("Rekam medis dokter harus terhubung dengan appointment miliknya.")
        try:
            self.c.execute("""INSERT INTO medical_records(pet_id,appointment_id,doctor_name,visit_date,complaint,diagnosis,treatment,medication,notes)
                VALUES(?,?,?,?,?,?,?,?,?)""", (pet_id, appointment_id, doctor_name, visit_date, complaint, diagnosis, treatment, medication, notes))
            # When a medicine inventory item is selected, deduct it in the same DB transaction using FEFO.
            if medicine_id and int(medicine_qty or 0) > 0:
                batches = self.c.execute("SELECT id,batch_code,quantity,expiry_date FROM medicine_batches WHERE medicine_id=? AND quantity>0 AND expiry_date>=date('now')", (medicine_id,)).fetchall()
                plan = fefo(batches, int(medicine_qty))
                for batch_id, code, used_qty in plan:
                    self.c.execute("UPDATE medicine_batches SET quantity=quantity-? WHERE id=?", (used_qty, batch_id))
                    self.c.execute("INSERT INTO usage_log(medicine_id,batch_id,quantity,purpose) VALUES(?,?,?,?)",
                                   (medicine_id, batch_id, used_qty, f"Rekam medis hewan ID {pet_id}"))
            if next_vaccine.strip() and vaccine_due.strip():
                due = self._iso_date(vaccine_due, "Tanggal vaksin")
                self.c.execute("INSERT INTO vaccinations(pet_id,vaccine_name,due_date) VALUES(?,?,?)", (pet_id, next_vaccine.strip(), due))
            self.c.commit()
        except Exception:
            self.c.rollback()
            raise

    def medical_records(self, pet_id=None, owner_id=None, doctor_id=None):
        sql = """SELECT m.id,m.appointment_id,p.name pet,m.doctor_name,m.visit_date,m.complaint,m.diagnosis,m.treatment,m.medication,m.notes
            FROM medical_records m JOIN pets p ON p.id=m.pet_id"""
        clauses, params = [], []
        if pet_id is not None: clauses.append("m.pet_id=?"); params.append(int(pet_id))
        if owner_id is not None: clauses.append("p.owner_id=?"); params.append(int(owner_id))
        if doctor_id is not None:
            clauses.append("m.appointment_id IN (SELECT id FROM appointments WHERE doctor_id=?)")
            params.append(int(doctor_id))
        if clauses: sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY m.visit_date DESC,m.id DESC"
        return [dict(r) for r in self.c.execute(sql, tuple(params))]

    def add_vaccination(self, pet_id, vaccine_name, due_date, notes=""):
        due_date = self._iso_date(due_date, "Tanggal vaksin")
        self.c.execute("INSERT INTO vaccinations(pet_id,vaccine_name,due_date,notes) VALUES(?,?,?,?)",
                       (pet_id, self._required(vaccine_name,"Nama vaksin"), due_date, notes))
        self.c.commit()

    def vaccinations(self, upcoming_only=False, owner_id=None):
        sql = """SELECT v.id,p.name pet,v.vaccine_name,v.due_date,v.status,v.notes
            FROM vaccinations v JOIN pets p ON p.id=v.pet_id"""
        clauses, params = [], []
        if upcoming_only: clauses.append("v.status='Terjadwal' AND v.due_date<=date('now','+30 day')")
        if owner_id is not None: clauses.append("p.owner_id=?"); params.append(int(owner_id))
        if clauses: sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY v.due_date"
        return [dict(r) for r in self.c.execute(sql, tuple(params))]

    def update_vaccination_status(self, vaccination_id, status):
        if status not in ("Terjadwal", "Selesai", "Dibatalkan"): raise ValueError("Status vaksinasi tidak valid.")
        self.c.execute("UPDATE vaccinations SET status=? WHERE id=?", (status, vaccination_id)); self.c.commit()

    # Pet hotel and kennel allocation ------------------------------------
    def book(self, pet_id, start, end, price=0, owner_id=None):
        start, end = self._iso_date(start, "Tanggal mulai"), self._iso_date(end, "Tanggal selesai")
        if end < start: raise ValueError("Tanggal selesai tidak boleh sebelum tanggal mulai.")
        pet = self.c.execute("SELECT kind,size,owner_id FROM pets WHERE id=?", (pet_id,)).fetchone()
        if not pet: raise ValueError("Hewan tidak ditemukan.")
        if owner_id is not None and int(pet[2]) != int(owner_id):
            raise ValueError("Anda hanya dapat memesan penitipan untuk hewan milik akun sendiri.")
        kennels = self.c.execute("SELECT code,allowed_size,allowed_kind,capacity FROM kennels").fetchall()
        bookings = self.c.execute("SELECT kennel_code,start_date,end_date FROM boarding WHERE status!='Check-out'").fetchall()
        code = allocate_kennel(pet[0], pet[1], kennels, bookings, start, end)
        self.c.execute("INSERT INTO boarding(pet_id,start_date,end_date,kennel_code,price) VALUES(?,?,?,?,?)",
                       (pet_id, start, end, code, float(price or 0)))
        self.c.commit(); return code

    def boarding(self, owner_id=None):
        sql = """SELECT b.id,b.pet_id,p.name pet,b.start_date,b.end_date,b.kennel_code,b.status,b.price
            FROM boarding b JOIN pets p ON p.id=b.pet_id"""
        params = ()
        if owner_id is not None: sql += " WHERE p.owner_id=?"; params = (int(owner_id),)
        sql += " ORDER BY b.start_date DESC"
        return [dict(r) for r in self.c.execute(sql, params)]

    def update_boarding_status(self, booking_id, status):
        if status not in ("Dipesan", "Check-in", "Check-out"): raise ValueError("Status penitipan tidak valid.")
        self.c.execute("UPDATE boarding SET status=? WHERE id=?", (status, booking_id)); self.c.commit()

    def update_boarding_price(self, booking_id, price):
        price = float(price)
        if price < 0: raise ValueError("Tarif penitipan tidak boleh negatif.")
        cur = self.c.execute("UPDATE boarding SET price=? WHERE id=?", (price, booking_id))
        if cur.rowcount == 0: raise ValueError("Reservasi penitipan tidak ditemukan.")
        self.c.commit()

    # Medicine inventory, FEFO, predictive restock ----------------------
    def add_medicine(self, name, category="Obat", unit="pcs", min_stock=5, unit_price=0):
        if int(min_stock) < 0 or float(unit_price or 0) < 0: raise ValueError("Stok minimum dan harga tidak boleh negatif.")
        self.c.execute("INSERT INTO medicine(name,category,unit,min_stock,unit_price) VALUES(?,?,?,?,?)",
                       (self._required(name,"Nama obat"), category or "Obat", unit or "pcs", int(min_stock), float(unit_price or 0)))
        self.c.commit(); return self.c.execute("SELECT last_insert_rowid()").fetchone()[0]

    def medicines(self):
        return [dict(r) for r in self.c.execute("""SELECT m.id,m.name,m.category,m.unit,m.min_stock,
            COALESCE(SUM(b.quantity),0) stock,MIN(CASE WHEN b.quantity>0 THEN b.expiry_date END) nearest_expiry,m.unit_price
            FROM medicine m LEFT JOIN medicine_batches b ON b.medicine_id=m.id
            GROUP BY m.id ORDER BY m.name""")]

    def add_batch(self, medicine_id, batch_code, quantity, expiry):
        expiry = self._iso_date(expiry, "Tanggal kedaluwarsa")
        if int(quantity) < 0: raise ValueError("Jumlah stok tidak boleh negatif.")
        self.c.execute("INSERT INTO medicine_batches(medicine_id,batch_code,quantity,expiry_date) VALUES(?,?,?,?)",
                       (medicine_id, self._required(batch_code,"Kode batch"), int(quantity), expiry)); self.c.commit()

    def batches(self, medicine_id=None):
        sql = """SELECT b.id,m.name medicine,b.batch_code,b.quantity,b.expiry_date,m.unit
            FROM medicine_batches b JOIN medicine m ON m.id=b.medicine_id"""
        params=()
        if medicine_id: sql += " WHERE b.medicine_id=?"; params=(medicine_id,)
        sql += " ORDER BY b.expiry_date"
        return [dict(r) for r in self.c.execute(sql,params)]

    def use(self, medicine_id, quantity, purpose=""):
        rows = self.c.execute("SELECT id,batch_code,quantity,expiry_date FROM medicine_batches WHERE medicine_id=? AND quantity>0 AND expiry_date>=date('now')",
                              (medicine_id,)).fetchall()
        plan = fefo(rows, int(quantity))
        for batch_id, code, used_qty in plan:
            self.c.execute("UPDATE medicine_batches SET quantity=quantity-? WHERE id=?", (used_qty,batch_id))
            self.c.execute("INSERT INTO usage_log(medicine_id,batch_id,quantity,purpose) VALUES(?,?,?,?)",
                           (medicine_id,batch_id,used_qty,purpose))
        self.c.commit()
        return plan

    def restock_forecast(self, horizon_days=14, history_days=30):
        horizon_days, history_days = int(horizon_days), int(history_days)
        if horizon_days <= 0 or history_days <= 0: raise ValueError("Periode prediksi harus lebih dari nol.")
        data=[]
        for med in self.medicines():
            used = self.c.execute("SELECT COALESCE(SUM(quantity),0) FROM usage_log WHERE medicine_id=? AND used_at>=datetime('now',?)",
                                  (med['id'], f"-{history_days} days")).fetchone()[0]
            daily = used / history_days
            suggestion = restock(med['stock'], daily, horizon_days)
            data.append({**med,"used_history":used,"daily_usage":daily,"suggested":suggestion,"horizon":horizon_days})
        return data

    def create_restock_decision(self, medicine_id, suggested_quantity, reason=""):
        self.c.execute("INSERT INTO restock_decisions(medicine_id,suggested_quantity,reason) VALUES(?,?,?)",
                       (medicine_id,int(suggested_quantity),reason)); self.c.commit()

    def restock_decisions(self, pending_only=False):
        sql = "SELECT r.*,m.name medicine FROM restock_decisions r JOIN medicine m ON m.id=r.medicine_id"
        if pending_only: sql += " WHERE r.status='Menunggu'"
        sql += " ORDER BY r.created_at DESC"
        return [dict(r) for r in self.c.execute(sql)]

    def resolve_restock(self, decision_id, status, approved_quantity=None):
        if status not in ("Disetujui","Ditolak"): raise ValueError("Keputusan tidak valid.")
        row=self.c.execute("SELECT suggested_quantity FROM restock_decisions WHERE id=?",(decision_id,)).fetchone()
        if not row: raise ValueError("Rekomendasi tidak ditemukan.")
        qty = int(approved_quantity if approved_quantity is not None else row[0])
        if qty < 0: raise ValueError("Jumlah pembelian tidak boleh negatif.")
        self.c.execute("UPDATE restock_decisions SET status=?,approved_quantity=?,reviewed_at=CURRENT_TIMESTAMP WHERE id=?",
                       (status,qty,decision_id)); self.c.commit()

    # Payments and reporting ---------------------------------------------
    def create_transaction(self, pet_id, items, payment_method="Tunai", status="Belum Dibayar", notes="", discount=0, appointment_id=None):
        if status not in ("Belum Dibayar","Lunas"): raise ValueError("Status pembayaran tidak valid.")
        pet = self.c.execute("SELECT owner_id FROM pets WHERE id=?", (pet_id,)).fetchone()
        if not pet: raise ValueError("Hewan tidak ditemukan.")
        if appointment_id is not None:
            appointment = self.c.execute(
                "SELECT pet_id,status FROM appointments WHERE id=?", (int(appointment_id),)
            ).fetchone()
            if not appointment:
                raise ValueError("Appointment tidak ditemukan.")
            if int(appointment["pet_id"]) != int(pet_id):
                raise ValueError("Tagihan harus menggunakan hewan dari appointment yang sama.")
            if appointment["status"] != "Selesai":
                raise ValueError("Tagihan dari appointment hanya dapat dibuat setelah pemeriksaan selesai.")
            if self.c.execute("SELECT 1 FROM transactions WHERE appointment_id=?", (int(appointment_id),)).fetchone():
                raise ValueError("Tagihan untuk appointment ini sudah pernah dibuat.")
        normalized=[]; subtotal=0.0
        for item in items:
            qty, price = float(item.get("quantity",1)), float(item.get("unit_price",0))
            if qty <= 0 or price < 0: raise ValueError("Kuantitas harus positif dan harga tidak boleh negatif.")
            line=qty*price; subtotal += line
            normalized.append((item.get("item_type","Layanan"),item["item_name"],qty,price,line))
        if not normalized:
            raise ValueError("Tagihan harus memiliki minimal satu item.")
        discount=float(discount or 0)
        if discount < 0 or discount > subtotal: raise ValueError("Diskon tidak valid.")
        total=subtotal-discount
        self.c.execute("""INSERT INTO transactions
            (pet_id,owner_id,appointment_id,subtotal,discount,total,payment_method,status,notes)
            VALUES(?,?,?,?,?,?,?,?,?)""",
            (pet_id,pet[0],appointment_id,subtotal,discount,total,payment_method,status,notes))
        tid=self.c.execute("SELECT last_insert_rowid()").fetchone()[0]
        self.c.executemany("INSERT INTO transaction_items(transaction_id,item_type,item_name,quantity,unit_price,line_total) VALUES(?,?,?,?,?,?)",
                           [(tid,*item) for item in normalized])
        self.c.commit(); return tid

    def create_transaction_from_appointment(self, appointment_id, payment_method="Tunai",
                                            status="Belum Dibayar", notes="", discount=0,
                                            extra_items=None):
        """Create one invoice from a completed appointment and link it to its customer."""
        appointment = self.c.execute("""SELECT a.id,a.pet_id,a.status,s.name service_name,
            s.category service_category,s.price service_price,p.name pet
            FROM appointments a JOIN services s ON s.id=a.service_id
            JOIN pets p ON p.id=a.pet_id WHERE a.id=?""", (int(appointment_id),)).fetchone()
        if not appointment:
            raise ValueError("Appointment tidak ditemukan.")
        if appointment["status"] != "Selesai":
            raise ValueError("Selesaikan pemeriksaan appointment terlebih dahulu sebelum membuat tagihan.")
        if self.c.execute("SELECT 1 FROM transactions WHERE appointment_id=?", (int(appointment_id),)).fetchone():
            raise ValueError("Tagihan untuk appointment ini sudah pernah dibuat.")
        items = [{"item_type": appointment["service_category"],
                  "item_name": appointment["service_name"],
                  "quantity": 1, "unit_price": appointment["service_price"]}]
        items.extend(extra_items or [])
        invoice_notes = notes.strip() or f"Tagihan appointment #{appointment_id} — {appointment['pet']}"
        return self.create_transaction(appointment["pet_id"], items, payment_method, status,
                                        invoice_notes, discount, appointment_id=int(appointment_id))

    def transactions(self, owner_id=None):
        sql = """SELECT t.id,t.appointment_id,p.name pet,o.name owner,t.transaction_date,
            t.subtotal,t.discount,t.total,t.payment_method,t.status,t.notes
            FROM transactions t LEFT JOIN pets p ON p.id=t.pet_id LEFT JOIN owners o ON o.id=t.owner_id"""
        params = ()
        if owner_id is not None: sql += " WHERE t.owner_id=?"; params = (int(owner_id),)
        sql += " ORDER BY t.transaction_date DESC,t.id DESC"
        return [dict(r) for r in self.c.execute(sql, params)]

    def transaction_items(self, transaction_id):
        return [dict(r) for r in self.c.execute("SELECT * FROM transaction_items WHERE transaction_id=?",(transaction_id,))]

    def update_payment_status(self, transaction_id, status):
        if status not in ("Belum Dibayar","Lunas"): raise ValueError("Status pembayaran tidak valid.")
        self.c.execute("UPDATE transactions SET status=? WHERE id=?",(status,transaction_id)); self.c.commit()

    def sales_trend(self, months=6):
        """Monthly paid-sales infographic data, including months with zero sales."""
        months = max(2, min(int(months), 24))
        today = date.today()
        current_month = today.replace(day=1)
        month_starts = []
        for offset in range(months - 1, -1, -1):
            year = current_month.year
            month = current_month.month - offset
            while month <= 0:
                month += 12
                year -= 1
            month_starts.append(date(year, month, 1))
        end_year, end_month = current_month.year, current_month.month + 1
        if end_month == 13:
            end_year += 1
            end_month = 1
        start_iso = month_starts[0].isoformat()
        end_iso = date(end_year, end_month, 1).isoformat()
        rows = self.c.execute("""SELECT strftime('%Y-%m',transaction_date) month,
            COALESCE(SUM(total),0) revenue,COUNT(*) transaction_count
            FROM transactions WHERE status='Lunas' AND date(transaction_date)>=? AND date(transaction_date)<?
            GROUP BY strftime('%Y-%m',transaction_date)""", (start_iso, end_iso)).fetchall()
        grouped = {r[0]: (float(r[1] or 0), int(r[2] or 0)) for r in rows}
        month_names = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
        result = []
        for month_start in month_starts:
            key = month_start.strftime("%Y-%m")
            revenue, count = grouped.get(key, (0.0, 0))
            result.append({"month": key, "label": f"{month_names[month_start.month-1]} {str(month_start.year)[-2:]}",
                           "revenue": revenue, "transaction_count": count})
        previous, current = result[-2]["revenue"], result[-1]["revenue"]
        change = ((current - previous) / previous * 100) if previous > 0 else None
        return {"months": result, "total_revenue": sum(x["revenue"] for x in result),
                "total_transactions": sum(x["transaction_count"] for x in result),
                "best_month": max(result, key=lambda x: x["revenue"]),
                "current_revenue": current, "previous_revenue": previous,
                "change_percent": change}

    def report_summary(self):
        today=date.today().isoformat()
        scalar=lambda sql,params=(): self.c.execute(sql,params).fetchone()[0]
        top=self.c.execute("""SELECT ti.item_name,SUM(ti.quantity) qty,SUM(ti.line_total) revenue
            FROM transaction_items ti JOIN transactions t ON t.id=ti.transaction_id
            WHERE ti.item_type!='Obat' AND t.status='Lunas'
            GROUP BY ti.item_name ORDER BY qty DESC LIMIT 5""").fetchall()
        return {
            "revenue_today": scalar("SELECT COALESCE(SUM(total),0) FROM transactions WHERE date(transaction_date)=? AND status='Lunas'",(today,)),
            "revenue_all": scalar("SELECT COALESCE(SUM(total),0) FROM transactions WHERE status='Lunas'"),
            "top_services":[dict(name=r[0],quantity=r[1],revenue=r[2]) for r in top],
        }

    def dashboard(self):
        # Accept optional SQL parameters for date-filtered dashboard metrics.
        q=lambda sql, params=(): self.c.execute(sql, params).fetchone()[0]
        today=date.today().isoformat()
        return {
            "owners":q("SELECT COUNT(*) FROM owners"), "pets":q("SELECT COUNT(*) FROM pets"),
            "appointments_today":q("SELECT COUNT(*) FROM appointments WHERE date(scheduled_at)=? AND status!='Dibatalkan'",(today,)),
            "queue":q("SELECT COUNT(*) FROM queue WHERE status='Menunggu'"),
            "boarding":q("SELECT COUNT(*) FROM boarding WHERE status='Check-in'"),
            "low_stock":q("SELECT COUNT(*) FROM (SELECT m.id FROM medicine m LEFT JOIN medicine_batches b ON b.medicine_id=m.id GROUP BY m.id HAVING COALESCE(SUM(b.quantity),0)<=m.min_stock)"),
            "vaccines_due":q("SELECT COUNT(*) FROM vaccinations WHERE status='Terjadwal' AND due_date<=date('now','+30 day')"),
            "revenue_today":q("SELECT COALESCE(SUM(total),0) FROM transactions WHERE date(transaction_date)=? AND status='Lunas'",(today,)),
        }
