"""Fictitious companies; names are fixed, numbers and addresses follow the seed."""

import random
from dataclasses import dataclass

from faker import Faker

from samples.nip import generate_nip

BUYER_NAME = "Nova Studio Sp. z o.o."
DOMESTIC_NAMES = (
    "Bitwise Sp. z o.o.",
    "ACME Sp. z o.o.",
    "Drukarnia Kaszuby S.A.",
    "Zielone Biuro s.c.",
    "Kancelaria Rubin Sp. k.",
)
# Vendors that have a contract but no sample invoice.
CONTRACT_ONLY_NAMES = (
    "TransKurier Polska Sp. z o.o.",
    "Serwis Klima-Max Sp. z o.o.",
    "Agencja Ochrony Tarcza Sp. z o.o.",
    "NetLink Telekom S.A.",
    "Czyste Biuro Sp. z o.o.",
    "Szkolenia Horyzont Sp. z o.o.",
    "Studio Foto Lumen s.c.",
)
FOREIGN_NAMES = {
    "CloudNine Inc.": ("USD", "500 Market Street, San Francisco, CA 94105, USA"),
    "Hostwerk GmbH": ("EUR", "Torstrasse 12, 10119 Berlin, Germany"),
}


@dataclass(frozen=True)
class Company:
    name: str
    address: str
    nip: str | None = None
    currency: str = "PLN"


@dataclass(frozen=True)
class Companies:
    buyer: Company
    domestic: dict[str, Company]
    foreign: list[Company]


def build_companies(rng: random.Random, fake: Faker) -> Companies:
    def polish(name: str) -> Company:
        return Company(name, fake.address().replace("\n", ", "), generate_nip(rng))

    return Companies(
        buyer=polish(BUYER_NAME),
        domestic={name: polish(name) for name in DOMESTIC_NAMES + CONTRACT_ONLY_NAMES},
        foreign=[
            Company(name, address, currency=currency)
            for name, (currency, address) in FOREIGN_NAMES.items()
        ],
    )
