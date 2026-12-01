"""Assemble the sample set; the same seed and date always give the same documents."""

import random
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from faker import Faker
from pydantic import BaseModel

from samples.companies import build_companies
from samples.contracts import build_contracts
from samples.invoices import build_invoices
from samples.models import SampleDocument
from samples.other_documents import build_other_documents
from samples.questions import build_agent_questions, build_rag_questions

# A paid invoice and a contract without auto-renewal, from vendors no question asks about.
SCANNED = ("faktura_011.pdf", "umowa_004.pdf")


def scan_of(document: SampleDocument) -> SampleDocument:
    file = document.file.replace(".pdf", "_skan.pdf")
    return document.model_copy(update={"file": file, "is_scan": True})


def build_documents(seed: int, today: date) -> list[SampleDocument]:
    rng = random.Random(seed)
    fake = Faker("pl_PL")
    fake.seed_instance(seed)
    companies = build_companies(rng, fake)
    documents = [
        *build_invoices(rng, companies, today),
        *build_contracts(rng, companies, today),
        *build_other_documents(rng, companies, today),
    ]
    by_file = {document.file: document for document in documents}
    return documents + [scan_of(by_file[file]) for file in SCANNED]


def write_jsonl(path: Path, lines: Sequence[str]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Bytes, so that Windows does not turn line endings into CRLF.
    path.write_bytes("".join(f"{line}\n" for line in lines).encode("utf-8"))
    return path


def write_expected(documents: list[SampleDocument], out: Path) -> Path:
    return write_jsonl(out / "expected.jsonl", [d.expected_line() for d in documents])


def write_questions(documents: list[SampleDocument], today: date, out: Path) -> None:
    questions: dict[str, Sequence[BaseModel]] = {
        "questions_rag.jsonl": build_rag_questions(documents),
        "questions_agent.jsonl": build_agent_questions(documents, today),
    }
    for name, rows in questions.items():
        write_jsonl(out / name, [row.model_dump_json() for row in rows])
