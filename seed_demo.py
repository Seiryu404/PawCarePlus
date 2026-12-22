"""Idempotent demo data seeder for PawCare+ presentation & testing."""
from datetime import date, datetime, timedelta
from pawcare.database import Database
from pawcare.services import Service


def seed_demo_data(db_path=None):
    import os
    db_path = db_path or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pawcare.db')
    db = Database(db_path)
    svc = Service(db)
    conn = db.conn
    today = date.today()

    # Check if already seeded
    if conn.execute("SELECT 1 FROM users WHERE username='drh_nadia'").fetchone():
        print("Data demo sudah pernah diisi. Tidak ada duplikasi yang dibuat.")
        db.close()
        return

    # 1. Demo Doctor Accounts
    d1 = svc.add_doctor_with_account(
        "drh. Nadia Kusuma", "Penyakit Dalam", "081234560001",
        "08:00", "17:00", "drh_nadia", "Dokter123!"
    )
    d1 = d1["doctor_id"] if isinstance(d1, dict) else d1
    d2 = svc.add_doctor_with_account(
        "drh. Raka Pratama", "Bedah & Ortopedi", "081234560002",
        "08:00", "17:00", "drh_raka", "Dokter123!"
    )
    d2 = d2["doctor_id"] if isinstance(d2, dict) else d2

    # 2. Demo Customer Accounts
    c1 = svc.register_customer("siti_demo", "Customer123!", "Siti Aisyah", "081234560101", "siti.aisyah@demo.id")
    c2 = svc.register_customer("budi_demo", "Customer123!", "Budi Santoso", "081234560102", "budi.santoso@demo.id")
    c3 = svc.register_customer("rani_demo", "Customer123!", "Rani Putri", "081234560103", "rani.putri@demo.id")

    # 3. Demo Pets
    p_mochi = svc.add_pet_for_owner(c1["owner_id"], "Mochi", "Kucing", "Kecil", 2, "Persia", 3.8, "Alergi ikan laut")
    p_coco = svc.add_pet_for_owner(c1["owner_id"], "Coco", "Anjing", "Sedang", 1, "Corgi", 9.2, "Aktif, ramah")
    p_buddy = svc.add_pet_for_owner(c2["owner_id"], "Buddy", "Anjing", "Besar", 3, "Golden Retriever", 28.5, "Cek kulit rutin")
    p_snowy = svc.add_pet_for_owner(c2["owner_id"], "Snowy", "Kelinci", "Kecil", 1, "Holland Lop", 1.7, "Sensitif suara keras")
    p_boba = svc.add_pet_for_owner(c3["owner_id"], "Boba", "Kucing", "Sedang", 4, "British Shorthair", 4.6, "Perlu booster tahunan")

    # Active services (ensure IDs exist)
    svcs = {s["name"]: s["id"] for s in svc.services()}
    s_konsul = svcs.get("Konsultasi", 1)
    s_cek = svcs.get("Pemeriksaan Kesehatan", 2)
    s_vaksin = svcs.get("Vaksinasi", 3)
    s_groom = svcs.get("Grooming", 4)

    # 4. Medicines & FEFO Batches (with 2 low-stock items for alert demo)
    m1 = svc.add_medicine("Vaksin Rabies 1ml", "Obat", "pcs", 10, 85000)
    svc.add_batch(m1, "RB-2026-A", 4, (today + timedelta(days=90)).isoformat())

    m2 = svc.add_medicine("Vaksin Tricat Trio", "Obat", "pcs", 12, 110000)
    svc.add_batch(m2, "TC-2026-B", 6, (today + timedelta(days=25)).isoformat())

    m3 = svc.add_medicine("Obat Tetes Telinga 15ml", "Obat", "btl", 8, 45000)
    svc.add_batch(m3, "OT-2026-C", 24, (today + timedelta(days=240)).isoformat())

    m4 = svc.add_medicine("Vitamin Bulu Omega-3", "Vitamin", "btl", 6, 65000)
    svc.add_batch(m4, "VT-2026-D", 18, (today + timedelta(days=180)).isoformat())

    m5 = svc.add_medicine("Shampoo Medis Anti-Jamur", "Perlengkapan", "btl", 6, 75000)
    svc.add_batch(m5, "SH-2026-E", 14, (today + timedelta(days=300)).isoformat())

    # Generate restock recommendations automatically for low-stock items
    try:
        svc.generate_restock_recommendations()
    except Exception:
        pass

    # 5. Appointments & Priority Queue
    t_str = today.isoformat()
    t_next = (today + timedelta(days=1)).isoformat()

    a1 = svc.add_appointment(p_mochi, d1, s_vaksin, f"{t_str} 09:00", "Tinggi", notes="Booster Tricat")
    svc.update_appointment_status(a1, "Selesai")

    a2 = svc.add_appointment(p_coco, d2, s_groom, f"{t_str} 10:00", "Normal", notes="Grooming medis")
    svc.update_appointment_status(a2, "Selesai")

    a3 = svc.add_appointment(p_buddy, d1, s_konsul, f"{t_str} 11:00", "Darurat", notes="Gatal parah di kulit & telinga")
    svc.update_appointment_status(a3, "Sedang Diperiksa")

    svc.add_appointment(p_snowy, d2, s_cek, f"{t_str} 13:30", "Normal", notes="Pemeriksaan gigi rutin")
    svc.add_appointment(p_boba, d1, s_vaksin, f"{t_next} 09:30", "Tinggi", notes="Vaksin tahunan")
    svc.add_appointment(p_mochi, d2, s_konsul, f"{t_next} 11:00", "Rendah", notes="Kontrol nafsu makan")

    # 6. Medical Records & Vaccinations
    svc.add_medical_record(
        p_mochi, "drh. Nadia Kusuma", t_str,
        "Jadwal vaksinasi booster", "Sehat, suhu normal 38.4 C",
        "Pemberian vaksin Tricat booster", "Tricat 1 dosis",
        "Observasi 15 menit pasca vaksin", "Rabies",
        (today + timedelta(days=180)).isoformat(),
        appointment_id=a1, doctor_id=d1
    )
    svc.add_medical_record(
        p_buddy, "drh. Nadia Kusuma", (today - timedelta(days=2)).isoformat(),
        "Garuk-garuk telinga kanan", "Otitis eksterna ringan",
        "Pembersihan kanal telinga & tetes obat", "Obat Tetes Telinga 2x/hari",
        "Kontrol ulang dalam 7 hari", "", "", appointment_id=a3, doctor_id=d1
    )
    svc.add_medical_record(
        p_coco, "drh. Raka Pratama", (today - timedelta(days=5)).isoformat(),
        "Pemeriksaan kulit & bulu", "Sehat, bulu sedikit rontok",
        "Grooming medis & rekomendasi vitamin", "Vitamin Bulu Omega-3",
        "Mandikan 2 minggu sekali", "", "", appointment_id=a2, doctor_id=d2
    )

    svc.add_vaccination(p_coco, "Rabies Tahunan", (today + timedelta(days=6)).isoformat(), "Bawa buku vaksin")
    svc.add_vaccination(p_boba, "F4 Dosis 2", (today + timedelta(days=3)).isoformat(), "Cek suhu sebelum suntik")
    svc.add_vaccination(p_buddy, "Eurican L Booster", (today + timedelta(days=14)).isoformat(), "Jadwal sore")
    vid_done = svc.add_vaccination(p_mochi, "Tricat Booster", t_str, "Selesai pada kunjungan pagi")
    svc.update_vaccination_status(vid_done, "Selesai")

    # 7. Pet Hotel Boarding
    b1 = svc.book(p_buddy, t_str, (today + timedelta(days=2)).isoformat(), 240000)
    b1_id = conn.execute("SELECT id FROM boarding WHERE pet_id=? ORDER BY id DESC LIMIT 1", (p_buddy,)).fetchone()[0]
    svc.update_boarding_status(b1_id, "Check-in")

    b2 = svc.book(p_mochi, (today + timedelta(days=1)).isoformat(), (today + timedelta(days=4)).isoformat(), 255000)

    b3 = svc.book(p_snowy, (today - timedelta(days=3)).isoformat(), (today - timedelta(days=1)).isoformat(), 150000)
    b3_id = conn.execute("SELECT id FROM boarding WHERE pet_id=? ORDER BY id DESC LIMIT 1", (p_snowy,)).fetchone()[0]
    svc.update_boarding_status(b3_id, "Check-out")

    # 8. Historical Paid Transactions across 6 months (for Sales Infographic Chart!)
    # Plus 2 Unpaid invoices for Customer Billing demo
    def add_hist_tx(pet_id, item_name, price, method, status, months_ago=0, day_offset=0):
        tx_id = svc.create_transaction(
            pet_id,
            [{"item_type": "Layanan", "item_name": item_name, "quantity": 1, "unit_price": price}],
            payment_method=method, status=status
        )
        dt = (today - timedelta(days=months_ago * 30 + day_offset)).isoformat() + " 10:30:00"
        conn.execute("UPDATE transactions SET transaction_date=? WHERE id=?", (dt, tx_id))
        conn.commit()
        return tx_id

    add_hist_tx(p_mochi, "Vaksinasi Tricat", 125000, "QRIS", "Lunas", months_ago=5, day_offset=2)
    add_hist_tx(p_buddy, "Konsultasi + Vitamin", 185000, "Transfer", "Lunas", months_ago=5, day_offset=10)
    add_hist_tx(p_coco, "Grooming Lengkap", 150000, "Tunai", "Lunas", months_ago=4, day_offset=4)
    add_hist_tx(p_boba, "Vaksinasi & Cek Rutin", 240000, "QRIS", "Lunas", months_ago=4, day_offset=12)
    add_hist_tx(p_buddy, "Pet Hotel 2 Malam", 320000, "Transfer", "Lunas", months_ago=3, day_offset=5)
    add_hist_tx(p_mochi, "Pemeriksaan Kesehatan", 190000, "QRIS", "Lunas", months_ago=3, day_offset=14)
    add_hist_tx(p_snowy, "Konsultasi & Perawatan Gigi", 280000, "Tunai", "Lunas", months_ago=2, day_offset=3)
    add_hist_tx(p_coco, "Pet Hotel 3 Malam + Grooming", 420000, "Transfer", "Lunas", months_ago=2, day_offset=9)
    add_hist_tx(p_boba, "Vaksinasi Tahunan + Obat", 390000, "QRIS", "Lunas", months_ago=1, day_offset=4)
    add_hist_tx(p_buddy, "Pemeriksaan Kulit + Obat Tetes", 310000, "Transfer", "Lunas", months_ago=1, day_offset=11)
    add_hist_tx(p_mochi, "Vaksinasi Tricat Booster", 275000, "QRIS", "Lunas", months_ago=0, day_offset=1)
    add_hist_tx(p_coco, "Pet Hotel + Grooming Medis", 480000, "Transfer", "Lunas", months_ago=0, day_offset=0)

    # 2 Unpaid invoices for Customer Billing demo
    add_hist_tx(p_mochi, "Kontrol Rutin & Vitamin", 145000, "QRIS", "Belum Dibayar", months_ago=0, day_offset=0)
    add_hist_tx(p_buddy, "Sewa Suite A-02 (2 Malam)", 240000, "Transfer", "Belum Dibayar", months_ago=0, day_offset=0)

    print("Berhasil mengisi seluruh data dummy dan akun demo PawCare+!")
    db.close()


if __name__ == "__main__":
    seed_demo_data()
