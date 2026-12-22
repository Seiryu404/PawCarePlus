"""Small, explicit algorithms used by PawCare+ business services."""
from datetime import datetime, timedelta

PRIORITY = {"Darurat": 0, "Tinggi": 1, "Normal": 2, "Rendah": 3}


def sort_queue(rows):
    """Rows must expose priority and created_at at positions 3 and 5."""
    return sorted(rows, key=lambda r: (PRIORITY.get(r[3], 99), r[5]))


def overlap(a, b, c, d):
    """Inclusive date-range overlap for ISO YYYY-MM-DD values."""
    return not (b < c or d < a)


def time_ranges_overlap(start_a, duration_a, start_b, duration_b):
    a = datetime.fromisoformat(start_a)
    b = datetime.fromisoformat(start_b)
    return a < b + timedelta(minutes=duration_b) and b < a + timedelta(minutes=duration_a)


def allocate_kennel(kind, size, kennels, bookings, start, end):
    """Return a compatible kennel with available capacity for the whole date range."""
    for kennel in kennels:
        code, allowed_size, allowed_kind = kennel[:3]
        capacity = kennel[3] if len(kennel) > 3 else 1
        if allowed_kind != kind or allowed_size != size:
            continue
        overlapping = sum(
            1 for booking in bookings
            if booking[0] == code and overlap(start, end, booking[1], booking[2])
        )
        if overlapping < capacity:
            return code
    raise ValueError("Tidak ada kandang yang cocok dan tersedia pada periode tersebut.")


def fefo(batches, amount):
    """Return FEFO plan. Accept (code, qty, expiry) or (id, code, qty, expiry)."""
    if amount <= 0:
        raise ValueError("Jumlah penggunaan harus lebih dari nol.")
    if not batches:
        raise ValueError("Tidak ada batch stok yang tersedia.")
    extended = len(batches[0]) == 4
    total = sum(row[2] if extended else row[1] for row in batches)
    if total < amount:
        raise ValueError("Stok obat tidak mencukupi.")
    remaining, plan = amount, []
    key_index = 3 if extended else 2
    for row in sorted(batches, key=lambda item: item[key_index]):
        if extended:
            batch_id, code, qty, expiry = row
        else:
            code, qty, expiry = row
            batch_id = None
        take = min(qty, remaining)
        if take:
            plan.append((batch_id, code, take) if extended else (code, take))
            remaining -= take
        if remaining == 0:
            break
    return plan


def restock(stock, daily_usage, days):
    if days <= 0:
        raise ValueError("Periode prediksi harus lebih dari nol.")
    return max(0, round(daily_usage * days) - stock)
