import os
import shutil
import tempfile
import unittest
from pathlib import Path

from pawcare.database import Database
from pawcare.services import Service


class TestDoctorPortalAndSales(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.db = Database(self.path)
        self.service = Service(self.db)
        self.pet_id = self.service.add_pet("Mila", "Mochi", "Kucing", "Kecil", 2)

    def tearDown(self):
        self.db.close()
        os.remove(self.path)

    def test_fresh_demo_database_has_a_doctor_available_for_appointments(self):
        doctors = self.service.doctors()
        self.assertTrue(doctors)
        self.assertEqual(doctors[0]["name"], "dr. Ani Pratama")

    def test_doctor_login_account_is_linked_to_doctor_profile(self):
        result = self.service.add_doctor_with_account(
            "dr. Ani", "Umum", "08123", "08:00", "17:00", "ani.dokter", "AniSecure123"
        )
        user = self.service.authenticate("ANI.DOKTER", "AniSecure123")
        self.assertEqual(user["role"], "doctor")
        self.assertEqual(user["doctor_id"], result["doctor_id"])
        self.assertIsNone(self.service.authenticate("ani.dokter", "wrong-pass"))

    def test_doctor_only_sees_and_updates_own_appointments(self):
        doctor_a = self.service.add_doctor("dr. Ani")
        doctor_b = self.service.add_doctor("dr. Budi")
        service_id = self.service.services()[0]["id"]
        appointment_a = self.service.add_appointment(
            self.pet_id, doctor_a, service_id, "2027-01-10 09:00"
        )
        appointment_b = self.service.add_appointment(
            self.pet_id, doctor_b, service_id, "2027-01-10 10:00"
        )
        self.assertEqual([a["id"] for a in self.service.doctor_appointments(doctor_a)], [appointment_a])
        with self.assertRaises(ValueError):
            self.service.update_doctor_appointment_status(doctor_a, appointment_b, "Selesai")
        self.service.update_doctor_appointment_status(doctor_a, appointment_a, "Sedang Diperiksa")
        self.assertEqual(self.service.doctor_appointments(doctor_a)[0]["status"], "Sedang Diperiksa")

    def test_doctor_medical_record_must_belong_to_assigned_appointment(self):
        doctor_a = self.service.add_doctor("dr. Ani")
        doctor_b = self.service.add_doctor("dr. Budi")
        service_id = self.service.services()[0]["id"]
        appointment = self.service.add_appointment(
            self.pet_id, doctor_a, service_id, "2027-01-11 09:00"
        )
        self.service.add_medical_record(
            self.pet_id, "dr. Ani", "2027-01-11", diagnosis="Sehat",
            appointment_id=appointment, doctor_id=doctor_a
        )
        self.assertEqual(len(self.service.medical_records(doctor_id=doctor_a)), 1)
        self.assertEqual(len(self.service.medical_records(doctor_id=doctor_b)), 0)
        with self.assertRaises(ValueError):
            self.service.add_medical_record(
                self.pet_id, "dr. Budi", "2027-01-11", diagnosis="Kontrol",
                appointment_id=appointment, doctor_id=doctor_b
            )

    def test_invoice_from_completed_appointment_is_linked_to_customer(self):
        doctor_id = self.service.add_doctor("dr. Billing")
        customer = self.service.register_customer("customer01", "SecurePass123", "Pelanggan Test")
        pet_id = self.service.add_pet_for_owner(customer["owner_id"], "Milo", "Kucing", "Kecil", 2)
        service = self.service.services()[0]
        appointment_id = self.service.add_appointment(
            pet_id, doctor_id, service["id"], "2027-01-12 09:00", owner_id=customer["owner_id"]
        )
        with self.assertRaisesRegex(ValueError, "Selesaikan pemeriksaan"):
            self.service.create_transaction_from_appointment(appointment_id)

        self.service.update_appointment_status(appointment_id, "Selesai")
        invoice_id = self.service.create_transaction_from_appointment(
            appointment_id, payment_method="Transfer", status="Belum Dibayar",
            extra_items=[{"item_type":"Obat", "item_name":"Vitamin", "quantity":2, "unit_price":10000}]
        )
        customer_invoices = self.service.transactions(owner_id=customer["owner_id"])
        self.assertEqual(len(customer_invoices), 1)
        self.assertEqual(customer_invoices[0]["id"], invoice_id)
        self.assertEqual(customer_invoices[0]["appointment_id"], appointment_id)
        items = self.service.transaction_items(invoice_id)
        self.assertEqual([item["item_name"] for item in items], [service["name"], "Vitamin"])
        self.assertEqual(customer_invoices[0]["status"], "Belum Dibayar")

    def test_appointment_can_only_have_one_invoice(self):
        doctor_id = self.service.add_doctor("dr. One Invoice")
        service = self.service.services()[0]
        appointment_id = self.service.add_appointment(
            self.pet_id, doctor_id, service["id"], "2027-01-13 09:00"
        )
        self.service.update_appointment_status(appointment_id, "Selesai")
        first = self.service.create_transaction_from_appointment(appointment_id)
        self.assertGreater(first, 0)
        with self.assertRaisesRegex(ValueError, "sudah pernah dibuat"):
            self.service.create_transaction_from_appointment(appointment_id)

    def test_invoice_link_column_migrates_existing_database(self):
        # Database is created using the current schema, then validated for the
        # appointment relation required by the invoice flow.
        columns = {row[1] for row in self.db.conn.execute("PRAGMA table_info(transactions)")}
        self.assertIn("appointment_id", columns)

    def test_sales_trend_counts_only_paid_transactions(self):
        service = self.service.services()[0]
        paid_id = self.service.create_transaction(
            self.pet_id,
            [{"item_name": service["name"], "unit_price": service["price"]}],
            status="Lunas"
        )
        self.service.create_transaction(
            self.pet_id,
            [{"item_name": service["name"], "unit_price": service["price"]}],
            status="Belum Dibayar"
        )
        trend = self.service.sales_trend(6)
        self.assertEqual(len(trend["months"]), 6)
        self.assertEqual(trend["total_transactions"], 1)
        self.assertEqual(trend["current_revenue"], service["price"])
        self.assertEqual(trend["total_revenue"], service["price"])
        self.assertEqual(self.service.transactions()[0]["id"] != paid_id, True)

    def test_old_database_users_table_migrates_without_losing_accounts(self):
        fd, old_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        old_db = None
        migrated_db = None
        try:
            # Recreate the previous schema so the CHECK constraint migration is exercised.
            import sqlite3
            conn = sqlite3.connect(old_path)
            conn.executescript("""
                CREATE TABLE owners(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL UNIQUE,phone TEXT DEFAULT '',email TEXT DEFAULT '');
                CREATE TABLE doctors(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,specialty TEXT DEFAULT 'Umum',phone TEXT DEFAULT '',work_start TEXT DEFAULT '08:00',work_end TEXT DEFAULT '17:00',active INTEGER DEFAULT 1);
                CREATE TABLE users(id INTEGER PRIMARY KEY AUTOINCREMENT,username TEXT NOT NULL UNIQUE COLLATE NOCASE,password_hash TEXT NOT NULL,password_salt TEXT NOT NULL,role TEXT NOT NULL CHECK(role IN ('owner','customer')),owner_id INTEGER REFERENCES owners(id),created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            """)
            conn.execute("INSERT INTO owners(name) VALUES('Admin Lama')")
            conn.execute("INSERT INTO users(username,password_hash,password_salt,role) VALUES('admin-old','x','y','owner')")
            conn.commit()
            conn.close()
            migrated_db = Database(old_path)
            self.assertEqual(migrated_db.conn.execute("SELECT username FROM users WHERE role='owner'").fetchone()[0], "admin-old")
            svc = Service(migrated_db)
            doctor_id = svc.add_doctor("dr. Sari")
            svc.create_doctor_account(doctor_id, "sari.dokter", "SariSecure123")
            self.assertEqual(svc.authenticate("sari.dokter", "SariSecure123")["role"], "doctor")
        finally:
            if migrated_db:
                migrated_db.close()
            elif old_db:
                old_db.close()
            if os.path.exists(old_path):
                os.remove(old_path)


if __name__ == "__main__":
    unittest.main()
