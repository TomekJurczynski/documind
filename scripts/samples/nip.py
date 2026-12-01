"""Polish tax identification number (NIP): checksum and random valid numbers."""

import random

WEIGHTS = (6, 5, 7, 2, 3, 4, 5, 6, 7)


def check_digit(first_nine: str) -> int:
    """Return the checksum; 10 means that no valid number starts with these digits."""
    return sum(w * int(d) for w, d in zip(WEIGHTS, first_nine, strict=True)) % 11


def is_valid_nip(nip: str) -> bool:
    return len(nip) == 10 and nip.isdigit() and check_digit(nip[:9]) == int(nip[9])


def generate_nip(rng: random.Random) -> str:
    while True:
        first_nine = str(rng.randint(100_000_000, 999_999_999))
        digit = check_digit(first_nine)
        if digit < 10:
            return f"{first_nine}{digit}"
