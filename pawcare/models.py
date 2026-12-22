"""Domain models illustrating core OOP concepts for the project."""
from abc import ABC, abstractmethod


class Hewan:
    def __init__(self, nama, usia, ukuran, ras="", berat=0):
        self._nama, self._usia, self._ukuran = nama, usia, ukuran
        self._ras, self._berat = ras, berat

    @property
    def nama(self): return self._nama
    @property
    def usia(self): return self._usia
    @property
    def ukuran(self): return self._ukuran
    @property
    def ras(self): return self._ras
    @property
    def berat(self): return self._berat


class Kucing(Hewan): pass
class Anjing(Hewan): pass
class Kelinci(Hewan): pass


class Layanan(ABC):
    def __init__(self, harga): self.harga = float(harga)
    @abstractmethod
    def hitung_biaya(self, jumlah=1): pass


class Konsultasi(Layanan):
    def hitung_biaya(self, jumlah=1): return self.harga * jumlah


class Vaksinasi(Layanan):
    def hitung_biaya(self, jumlah=1): return self.harga * jumlah


class Grooming(Layanan):
    def hitung_biaya(self, jumlah=1): return self.harga * jumlah
