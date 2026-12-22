import os
import tempfile
import unittest
from pawcare.database import Database
from pawcare.services import Service


class TestPawCareAuthentication(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.db = Database(self.path)
        self.s = Service(self.db)

    def tearDown(self):
        self.db.close()
        os.remove(self.path)

    def test_default_clinic_owner_account(self):
        user = self.s.authenticate("admin", "12345678")
        self.assertIsNotNone(user)
        self.assertEqual(user["role"], "owner")
        self.assertIsNone(self.s.authenticate("admin", "wrong-password"))

    def test_customer_registration_and_login(self):
        created = self.s.register_customer(
            "mila.pet", "MilaSecure123", "Mila Putri", "0812345678", "mila@example.com"
        )
        user = self.s.authenticate("MILA.PET", "MilaSecure123")
        self.assertIsNotNone(user)
        self.assertEqual(user["role"], "customer")
        self.assertEqual(user["owner_id"], created["owner_id"])

    def test_customer_data_is_scoped_to_own_account(self):
        self.s.register_customer("mila.pet", "MilaSecure123", "Mila Putri")
        self.s.register_customer("budi.pet", "BudiSecure123", "Budi Santoso")
        mila = self.s.authenticate("mila.pet", "MilaSecure123")
        budi = self.s.authenticate("budi.pet", "BudiSecure123")
        self.s.add_pet_for_owner(mila["owner_id"], "Mochi", "Kucing", "Kecil", 2)
        self.s.add_pet_for_owner(budi["owner_id"], "Bruno", "Anjing", "Sedang", 3)
        self.assertEqual([p["pet"] for p in self.s.pets(owner_id=mila["owner_id"])], ["Mochi"])
        self.assertEqual([p["pet"] for p in self.s.pets(owner_id=budi["owner_id"])], ["Bruno"])

    def test_customer_cannot_book_appointment_for_another_account_pet(self):
        self.s.register_customer("mila.pet", "MilaSecure123", "Mila Putri")
        self.s.register_customer("budi.pet", "BudiSecure123", "Budi Santoso")
        mila = self.s.authenticate("mila.pet", "MilaSecure123")
        budi = self.s.authenticate("budi.pet", "BudiSecure123")
        other_pet_id = self.s.add_pet_for_owner(budi["owner_id"], "Bruno", "Anjing", "Sedang", 3)
        self.s.add_doctor("dr. Ani", "Umum")
        doctor_id = self.s.doctors()[0]["id"]
        service_id = self.s.services()[0]["id"]
        with self.assertRaises(ValueError):
            self.s.add_appointment(other_pet_id, doctor_id, service_id,
                                   "2026-12-20 10:00", owner_id=mila["owner_id"])

    def test_customer_cannot_reserve_another_account_pet(self):
        self.s.register_customer("mila.pet", "MilaSecure123", "Mila Putri")
        self.s.register_customer("budi.pet", "BudiSecure123", "Budi Santoso")
        mila = self.s.authenticate("mila.pet", "MilaSecure123")
        budi = self.s.authenticate("budi.pet", "BudiSecure123")
        other_pet_id = self.s.add_pet_for_owner(budi["owner_id"], "Bruno", "Anjing", "Sedang", 3)
        with self.assertRaises(ValueError):
            self.s.book(other_pet_id, "2026-12-20", "2026-12-22", owner_id=mila["owner_id"])

    def test_customer_history_lists_are_owner_scoped(self):
        self.s.register_customer("mila.pet", "MilaSecure123", "Mila Putri")
        self.s.register_customer("budi.pet", "BudiSecure123", "Budi Santoso")
        mila = self.s.authenticate("mila.pet", "MilaSecure123")
        budi = self.s.authenticate("budi.pet", "BudiSecure123")
        mila_pet = self.s.add_pet_for_owner(mila["owner_id"], "Mochi", "Kucing", "Kecil", 2)
        budi_pet = self.s.add_pet_for_owner(budi["owner_id"], "Bruno", "Anjing", "Sedang", 3)
        self.s.add_doctor("dr. Ani", "Umum")
        doctor_id = self.s.doctors()[0]["id"]
        service = self.s.services()[0]
        self.s.add_appointment(mila_pet, doctor_id, service["id"], "2026-12-20 09:00", owner_id=mila["owner_id"])
        self.s.add_appointment(budi_pet, doctor_id, service["id"], "2026-12-20 10:00", owner_id=budi["owner_id"])
        self.s.add_medical_record(mila_pet, "dr. Ani", "2026-12-20", diagnosis="Sehat")
        self.s.add_medical_record(budi_pet, "dr. Ani", "2026-12-20", diagnosis="Kontrol")
        self.s.add_vaccination(mila_pet, "Rabies", "2027-01-10")
        self.s.add_vaccination(budi_pet, "Distemper", "2027-01-11")
        self.s.book(mila_pet, "2026-12-21", "2026-12-22", 50000, owner_id=mila["owner_id"])
        self.s.book(budi_pet, "2026-12-23", "2026-12-24", 70000, owner_id=budi["owner_id"])
        tid_mila = self.s.create_transaction(mila_pet, [{"item_name":"Konsultasi", "unit_price":service["price"]}], status="Lunas")
        self.s.create_transaction(budi_pet, [{"item_name":"Konsultasi", "unit_price":service["price"]}], status="Lunas")
        self.assertEqual(len(self.s.appointments(owner_id=mila["owner_id"])), 1)
        self.assertEqual(len(self.s.medical_records(owner_id=mila["owner_id"])), 1)
        self.assertEqual(len(self.s.vaccinations(owner_id=mila["owner_id"])), 1)
        self.assertEqual(len(self.s.boarding(owner_id=mila["owner_id"])), 1)
        self.assertEqual([t["id"] for t in self.s.transactions(owner_id=mila["owner_id"])], [tid_mila])

    def test_username_duplicate_and_password_validation(self):
        self.s.register_customer("mila.pet", "MilaSecure123", "Mila Putri")
        with self.assertRaises(ValueError):
            self.s.register_customer("MILA.PET", "AnotherPass123", "Nama Lain")
        with self.assertRaises(ValueError):
            self.s.register_customer("short", "123", "Nama Lain")


if __name__ == "__main__":
    unittest.main()
