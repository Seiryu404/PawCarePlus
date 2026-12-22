import unittest
from pawcare.algorithms import overlap, allocate_kennel, fefo, restock, time_ranges_overlap

class TestPawCareAlgorithms(unittest.TestCase):
    def test_overlap(self):
        self.assertTrue(overlap("2026-12-01","2026-12-03","2026-12-03","2026-12-04"))
    def test_kennel(self):
        self.assertEqual(allocate_kennel("Kucing","Kecil",[("K1","Kecil","Kucing"),("K2","Kecil","Kucing")],[("K1","2026-12-01","2026-12-05")],"2026-12-02","2026-12-03"),"K2")
    def test_fefo(self):
        self.assertEqual(fefo([("B2",10,"2027-03-01"),("B1",4,"2027-01-01")],6),[("B1",4),("B2",2)])
    def test_fefo_db_shape(self):
        self.assertEqual(fefo([(2,"B2",10,"2027-03-01"),(1,"B1",4,"2027-01-01")],6),[(1,"B1",4),(2,"B2",2)])
    def test_fefo_shortage(self):
        with self.assertRaises(ValueError): fefo([("B1",1,"2027-01-01")],2)
    def test_restock(self): self.assertEqual(restock(5,2,7),9)
    def test_doctor_time_overlap(self):
        self.assertTrue(time_ranges_overlap("2026-12-10 09:00",30,"2026-12-10 09:20",30))
        self.assertFalse(time_ranges_overlap("2026-12-10 09:00",30,"2026-12-10 09:30",30))

if __name__=="__main__": unittest.main()
