from datetime import date

import pytest

from documind.schemas.domain import DocType
from samples.dataset import build_documents
from samples.models import ContractFields, InvoiceFields, SampleDocument

DATES = [date(2026, 1, 1), date(2028, 2, 29), date(2026, 12, 31)]
SCANS = {"faktura_011_skan.pdf": "faktura_011.pdf", "umowa_004_skan.pdf": "umowa_004.pdf"}


@pytest.fixture(params=DATES, ids=str)
def documents(request: pytest.FixtureRequest) -> dict[str, SampleDocument]:
    return {d.file: d for d in build_documents(seed=42, today=request.param)}


def of_type(documents: dict[str, SampleDocument], doc_type: DocType) -> list[SampleDocument]:
    return [d for d in documents.values() if d.doc_type == doc_type]


def test_the_set_has_40_files(documents: dict[str, SampleDocument]) -> None:
    assert len(documents) == 40
    assert all(page.strip() for d in documents.values() for page in d.pages)


def test_offers_use_contract_vocabulary_but_have_no_data(
    documents: dict[str, SampleDocument],
) -> None:
    offers = of_type(documents, DocType.OFFER)

    assert len(offers) == 4
    for offer in offers:
        text = "\n".join(offer.pages)
        assert offer.data is None
        assert not offer.expect_review
        assert "OFERTA" in text
        for word in ("Przedmiot", "Wynagrodzenie", "Termin płatności", "wypowiedzenia", "umow"):
            assert word in text, f"{offer.file}: {word}"


def test_other_documents_are_rules_and_a_meeting_note(
    documents: dict[str, SampleDocument],
) -> None:
    others = of_type(documents, DocType.OTHER)

    assert [d.file for d in others] == ["regulamin_001.pdf", "notatka_001.pdf"]
    assert all(d.data is None and not d.expect_review for d in others)


def test_scans_repeat_content_and_data_of_the_originals(
    documents: dict[str, SampleDocument],
) -> None:
    assert {file for file, d in documents.items() if d.is_scan} == set(SCANS)
    for scan_file, original_file in SCANS.items():
        scan, original = documents[scan_file], documents[original_file]
        assert (scan.doc_type, scan.pages, scan.data, scan.expect_review) == (
            original.doc_type,
            original.pages,
            original.data,
            False,
        )


def test_scanned_documents_cannot_change_the_alerts(
    documents: dict[str, SampleDocument],
) -> None:
    invoice = documents["faktura_011.pdf"].data
    contract = documents["umowa_004.pdf"].data

    assert isinstance(invoice, InvoiceFields) and invoice.paid
    assert isinstance(contract, ContractFields) and not contract.auto_renewal
