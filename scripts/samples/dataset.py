"""Assemble the sample set; the same seed and date always give the same documents."""

import random
from datetime import date
from pathlib import Path

from faker import Faker

from samples.companies import build_companies
from samples.contracts import build_contracts
from samples.invoices import build_invoices
from samples.models import SampleDocument


def build_documents(seed: int, today: date) -> list[SampleDocument]:
    rng = random.Random(seed)
    fake = Faker("pl_PL")
    fake.seed_instance(seed)
    companies = build_companies(rng, fake)
    return build_invoices(rng, companies, today) + build_contracts(rng, companies, today)


def write_expected(documents: list[SampleDocument], out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    path = out / "expected.jsonl"
    lines = "".join(document.expected_line() + "\n" for document in documents)
    # Bytes, so that Windows does not turn line endings into CRLF.
    path.write_bytes(lines.encode("utf-8"))
    return path
