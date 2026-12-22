import os, tempfile, unittest
from pawcare.database import Database
from pawcare.services import Service

class TestPawCareServices(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix='.db'); os.close(fd)
        self.db = Database(self.path); self.s = Service(self.db)
        self.pet_id = self.s.add_pet('Budi','Milo','Kucing','Kecil',2,'Persia',4.2)
    def tearDown(self):
        self.db.close(); os.remove(self.path)

    def test_dashboard_supports_parameterized_queries(self):
        data = self.s.dashboard()
        self.assertEqual(data['owners'], 1)
        self.assertEqual(data['pets'], 1)
        self.assertIn('appointments_today', data)
        self.assertIn('revenue_today', data)

    def test_same_owner_can_have_multiple_pets(self):
        self.s.add_pet('Budi','Luna','Kucing','Kecil',1)
        self.assertEqual(len([p for p in self.s.pets() if p['owner']=='Budi']), 2)

    def test_appointment_and_collision_validation(self):
        self.s.add_doctor('dr. Ani','Umum')
        doctor=self.s.doctors()[0]['id']; service=self.s.services()[0]['id']
        self.s.add_appointment(self.pet_id,doctor,service,'2026-12-20 09:00','Normal')
        with self.assertRaises(ValueError):
            self.s.add_appointment(self.pet_id,doctor,service,'2026-12-20 09:15','Darurat')
        with self.assertRaises(ValueError):
            self.s.add_appointment(self.pet_id,doctor,service,'2026-12-20 18:00','Normal')
        self.assertEqual(self.s.queue()[0]['priority'],'Normal')

    def test_boarding_and_status(self):
        kennel=self.s.book(self.pet_id,'2026-12-20','2026-12-22',100000)
        self.assertEqual(kennel,'K-01')
        booking=self.s.boarding()[0]['id']
        self.s.update_boarding_status(booking,'Check-in')
        self.assertEqual(self.s.boarding()[0]['status'],'Check-in')

    def test_boarding_price_can_be_set_by_clinic_owner(self):
        self.s.book(self.pet_id,'2026-12-20','2026-12-22',0)
        booking=self.s.boarding()[0]['id']
        self.assertEqual(self.s.boarding()[0]['price'],0)
        self.s.update_boarding_price(booking,150000)
        self.assertEqual(self.s.boarding()[0]['price'],150000)
        with self.assertRaises(ValueError):
            self.s.update_boarding_price(booking,-1)

    def test_fefo_inventory_and_medical_record(self):
        med=self.s.add_medicine('Vitamin','Vitamin','botol',2,15000)
        self.s.add_batch(med,'B-LATE',10,'2027-06-01')
        self.s.add_batch(med,'B-EARLY',5,'2027-01-01')
        self.s.add_medical_record(self.pet_id,'dr. Ani','2026-12-10',diagnosis='Sehat',medicine_id=med,medicine_qty=6)
        batches=self.s.batches(med)
        qty={b['batch_code']:b['quantity'] for b in batches}
        self.assertEqual(qty['B-EARLY'],0); self.assertEqual(qty['B-LATE'],9)

    def test_vaccination_and_transaction(self):
        self.s.add_vaccination(self.pet_id,'Rabies','2026-12-25')
        self.assertEqual(len(self.s.vaccinations()),1)
        service=self.s.services()[0]
        tid=self.s.create_transaction(self.pet_id,[{'item_type':'Klinik','item_name':service['name'],'quantity':2,'unit_price':service['price']}],status='Lunas')
        self.assertGreater(self.s.transactions()[0]['total'],0)
        self.s.update_payment_status(tid,'Belum Dibayar')
        self.assertEqual(self.s.transactions()[0]['status'],'Belum Dibayar')

    def test_transaction_can_include_medicine_and_service(self):
        med=self.s.add_medicine('Salep','Obat','tube',2,20000)
        service=self.s.services()[0]
        tid=self.s.create_transaction(self.pet_id,[
            {'item_type':'Klinik','item_name':service['name'],'quantity':1,'unit_price':service['price']},
            {'item_type':'Obat','item_name':'Salep','quantity':2,'unit_price':20000}],status='Lunas')
        self.assertEqual(len(self.s.transaction_items(tid)),2)


    def test_service_catalog_can_be_edited(self):
        original = self.s.services()[0]
        self.s.update_service(original['id'], 'Konsultasi Premium', 'Klinik', 175000, 45)
        updated = next(x for x in self.s.services() if x['id'] == original['id'])
        self.assertEqual(updated['name'], 'Konsultasi Premium')
        self.assertEqual(updated['price'], 175000)
        self.assertEqual(updated['duration'], 45)

    def test_edited_service_price_is_used_for_new_transactions(self):
        original = self.s.services()[0]
        self.s.update_service(original['id'], original['name'], original['category'], 210000, original['duration'])
        current = next(x for x in self.s.services() if x['id'] == original['id'])
        tid = self.s.create_transaction(self.pet_id, [{
            'item_type': current['category'], 'item_name': current['name'],
            'quantity': 1, 'unit_price': current['price']
        }], status='Lunas')
        self.assertEqual(self.s.transactions()[0]['id'], tid)
        self.assertEqual(self.s.transactions()[0]['total'], 210000)


    def test_historical_transaction_keeps_original_service_price(self):
        original = self.s.services()[0]
        tid = self.s.create_transaction(self.pet_id, [{
            'item_type': original['category'], 'item_name': original['name'],
            'quantity': 1, 'unit_price': original['price']
        }], status='Lunas')
        old_total = next(t['total'] for t in self.s.transactions() if t['id'] == tid)
        self.s.update_service(original['id'], original['name'], original['category'], 300000, original['duration'])
        new_total = next(t['total'] for t in self.s.transactions() if t['id'] == tid)
        self.assertEqual(new_total, old_total)

    def test_service_edit_rejects_negative_price_and_duplicate_name(self):
        services = self.s.services()
        with self.assertRaises(ValueError):
            self.s.update_service(services[0]['id'], services[0]['name'], services[0]['category'], -1, 30)
        with self.assertRaises(ValueError):
            self.s.update_service(services[0]['id'], services[1]['name'], services[0]['category'], 80000, 30)

    def test_service_can_be_deactivated_without_erasing_history(self):
        self.s.add_doctor('dr. Lala', 'Umum')
        doctor_id = self.s.doctors()[0]['id']
        service_id = self.s.services()[0]['id']
        self.s.add_appointment(self.pet_id, doctor_id, service_id, '2026-12-21 10:00', 'Normal')
        self.s.deactivate_service(service_id)
        self.assertNotIn(service_id, [x['id'] for x in self.s.services()])
        self.assertEqual(len(self.s.appointments()), 1)

    def test_restock_recommendation_approval(self):
        med=self.s.add_medicine('Antiseptik','Obat','botol',5)
        self.s.create_restock_decision(med,12,'Pemakaian 30 hari')
        pending=self.s.restock_decisions(pending_only=True)[0]
        self.s.resolve_restock(pending['id'],'Disetujui',10)
        reviewed=self.s.restock_decisions()[0]
        self.assertEqual(reviewed['approved_quantity'],10)
        self.assertEqual(reviewed['status'],'Disetujui')

if __name__ == '__main__': unittest.main()
