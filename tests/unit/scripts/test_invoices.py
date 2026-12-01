import re
from datetime import date, timedelta
from decimal import Decimal

import pytest

from documind.schemas.domain import DocType
from samples.dataset import build_documents
from samples.models import InvoiceFields, SampleDocument
from samples.nip import is_valid_nip

# Year start, leap day and year end: the traps must not depend on the calendar.
DATES = [date(2026, 1, 1), date(2028, 2, 29), date(2026, 12, 31)]


def invoices(today: date) -> list[tuple[SampleDocument, InvoiceFields]]:
    return [
        (document, document.data)
        for document in build_documents(seed=42, today=today)
        if isinstance(document.data, InvoiceFields) and not document.is_scan
    ]


def amount(text: str, label: str) -> Decimal:
    """Read "label: 1 234,56 zł" or "label: 1,234.56 USD" from the page text."""
    found = re.search(rf"{label}: (-?[\d ,.]+?) (zł|USD|EUR)", text)
    assert found, label
    number, currency = found.groups()
    if currency == "zł":
        return Decimal(number.replace(" ", "").replace(",", "."))
    return Decimal(number.replace(",", ""))


@pytest.fixture(params=DATES, ids=str)
def today(request: pytest.FixtureRequest) -> date:
    value: date = request.param
    return value


def test_counts_match_specification(today: date) -> None:
    found = invoices(today)
    foreign = [data for _, data in found if data.currency != "PLN"]

    assert len(found) == 18
    assert len(foreign) == 4
    assert {data.currency for data in foreign} == {"USD", "EUR"}
    assert all(document.doc_type == DocType.INVOICE for document, _ in found)
    assert len({document.file for document, _ in found}) == 18
    assert len({data.number for _, data in found}) == 18


def test_exactly_three_invoices_are_overdue_and_unpaid(today: date) -> None:
    overdue = [
        (document, data)
        for document, data in invoices(today)
        if data.due_date is not None and data.due_date < today and not data.paid
    ]

    assert len(overdue) == 3
    assert not any(document.expect_review for document, _ in overdue)


def test_unpaid_but_not_due_invoices_stay_so_for_a_month(today: date) -> None:
    for _, data in invoices(today):
        if not data.paid and data.due_date is not None and data.due_date >= today:
            assert data.due_date >= today + timedelta(days=30)


def test_paid_follows_from_the_amounts_on_the_page(today: date) -> None:
    partially_paid = 0
    for document, data in invoices(today):
        page = document.pages[0]
        if data.gross < 0:
            continue  # corrections have their own rule, tested below
        domestic = data.currency == "PLN"
        paid = amount(page, "Zapłacono" if domestic else "Amount paid")
        remaining = amount(page, "Pozostało do zapłaty" if domestic else "Amount due")

        assert data.paid is (remaining == 0)
        assert paid + remaining == data.gross
        partially_paid += paid > 0 and remaining > 0

    assert partially_paid >= 1


def test_only_the_trap_invoices_need_review(today: date) -> None:
    bad_nip, bad_sum = [], []
    for document, data in invoices(today):
        broken_nip = data.seller_nip is not None and not is_valid_nip(data.seller_nip)
        broken_sum = data.net + data.vat != data.gross
        assert document.expect_review is (broken_nip or broken_sum)
        bad_nip += [document] if broken_nip else []
        bad_sum += [document] if broken_sum else []

    assert (len(bad_nip), len(bad_sum)) == (1, 1)
    assert bad_nip != bad_sum


def test_one_domestic_invoice_is_a_correction(today: date) -> None:
    corrections = [(d, data) for d, data in invoices(today) if "KORYGUJĄCA" in d.pages[0]]

    assert len(corrections) == 1
    assert corrections[0][1].gross < 0


def test_correction_states_the_refund_and_leaves_nothing_to_pay(today: date) -> None:
    document, data = next((d, data) for d, data in invoices(today) if data.gross < 0)
    page = document.pages[0]

    assert amount(page, "Kwota do zwrotu") == -data.gross
    assert amount(page, "Pozostało do zapłaty") == 0
    assert "Zapłacono" not in page
    assert data.paid is True


def test_foreign_invoices_have_no_nip_and_use_us_dates(today: date) -> None:
    for document, data in invoices(today):
        if data.currency == "PLN":
            assert data.seller_nip is not None
            continue
        assert data.seller_nip is None
        assert f"Invoice date: {data.issue_date:%m/%d/%Y}" in document.pages[0]


def test_page_text_contains_the_expected_values(today: date) -> None:
    for document, data in invoices(today):
        page = document.pages[0]
        assert data.number in page
        assert data.seller_name in page
        for nip in (data.seller_nip, data.buyer_nip):
            assert nip is None or nip in page.replace("-", "")
