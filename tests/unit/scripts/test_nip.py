import random

import pytest

from samples.nip import generate_nip, is_valid_nip


@pytest.mark.parametrize(
    ("nip", "valid"),
    [
        ("1234563218", True),
        ("1234563219", False),
        ("123456321", False),
        ("123456321a", False),
        # weighted sum mod 11 equals 10: no check digit exists
        ("1234567890", False),
    ],
)
def test_checksum(nip: str, valid: bool) -> None:
    assert is_valid_nip(nip) is valid


def test_generated_numbers_are_valid() -> None:
    rng = random.Random(1)  # noqa: S311

    assert all(is_valid_nip(generate_nip(rng)) for _ in range(500))
