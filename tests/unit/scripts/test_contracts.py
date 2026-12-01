import re
from datetime import date, timedelta

import pytest

from documind.schemas.domain import DocType
from samples.dataset import build_documents
from samples.models import ContractFields, SampleDocument
from samples.nip import is_valid_nip

DATES = [date(2026, 1, 1), date(2028, 2, 29), date(2026, 12, 31)]
Contracts = list[tuple[SampleDocument, ContractFields]]


def of_kind(today: date, prefix: str) -> Contracts:
    return [
        (document, document.data)
        for document in build_documents(seed=42, today=today)
        if isinstance(document.data, ContractFields)
        and document.file.startswith(prefix)
        and not document.is_scan
    ]


def to_terminate(found: Contracts, today: date, days: int = 60) -> list[str]:
    """The business rule from docs/spec.md: last day to give notice is within `days`."""
    names = []
    for _, data in found:
        if not data.auto_renewal or data.end_date is None or data.notice_period_days is None:
            continue
        last_day = data.end_date - timedelta(days=data.notice_period_days)
        if today <= last_day <= today + timedelta(days=days):
            names.append(data.counterparty)
    return names


def text_of(document: SampleDocument) -> str:
    return "\n".join(document.pages)


@pytest.fixture(params=DATES, ids=str)
def today(request: pytest.FixtureRequest) -> date:
    value: date = request.param
    return value


def test_counts_and_pages(today: date) -> None:
    contracts, annexes = of_kind(today, "umowa_"), of_kind(today, "aneks_")

    assert (len(contracts), len(annexes)) == (12, 2)
    assert len({data.counterparty for _, data in contracts}) == 12
    assert all(d.doc_type == DocType.CONTRACT for d, _ in contracts + annexes)
    assert all(2 <= len(d.pages) <= 4 for d, _ in contracts)
    assert not any(d.expect_review for d, _ in contracts + annexes)


@pytest.mark.parametrize("days_later", [0, 10, 20])
def test_exactly_two_contracts_must_be_terminated_within_60_days(
    today: date, days_later: int
) -> None:
    # Annexes included: they must not add a third row to the alert.
    everything = of_kind(today, "")

    found = to_terminate(everything, today + timedelta(days=days_later))

    assert found == ["Bitwise Sp. z o.o.", "ACME Sp. z o.o."]


def test_some_contract_ends_soon_but_does_not_renew(today: date) -> None:
    assert any(
        not data.auto_renewal
        and data.end_date is not None
        and data.notice_period_days is not None
        and today <= data.end_date - timedelta(days=data.notice_period_days)
        and data.end_date - timedelta(days=data.notice_period_days) <= today + timedelta(days=60)
        for _, data in of_kind(today, "umowa_")
    )


def test_one_contract_is_open_ended(today: date) -> None:
    open_ended = [(d, data) for d, data in of_kind(today, "umowa_") if data.end_date is None]

    assert len(open_ended) == 1
    assert "na czas nieokreślony" in text_of(open_ended[0][0])
    assert open_ended[0][1].auto_renewal is False


def test_three_months_notice_is_expected_as_90_days(today: date) -> None:
    found = [data for d, data in of_kind(today, "umowa_") if "3 miesiące" in text_of(d)]

    assert [data.notice_period_days for data in found] == [90]


def test_bitwise_penalty_is_hidden_in_paragraph_9_on_page_4(today: date) -> None:
    document = next(
        d for d, data in of_kind(today, "umowa_") if data.counterparty.startswith("Bitwise")
    )

    assert len(document.pages) == 4
    assert "§ 9. Kary umowne" in document.pages[3]
    assert "za każdy dzień opóźnienia" in document.pages[3]
    assert not any("kar" in page.lower().split() for page in document.pages[:3])
    assert not any("karę umowną" in page or "Kary umowne" in page for page in document.pages[:3])


def test_demo_contracts_have_payment_terms_and_penalties(today: date) -> None:
    by_name = {data.counterparty.split()[0]: text_of(d) for d, data in of_kind(today, "umowa_")}

    for name in ("Bitwise", "ACME", "Drukarnia"):
        assert "Termin płatności faktury wynosi" in by_name[name]
    assert "za każdy dzień opóźnienia" in by_name["ACME"]


def test_expected_values_are_written_in_the_contract(today: date) -> None:
    for document, data in of_kind(today, "umowa_"):
        text = text_of(document)
        assert data.counterparty in text
        assert data.counterparty_nip is not None
        assert is_valid_nip(data.counterparty_nip)
        assert data.counterparty_nip in text
        assert data.subject in text
        assert data.start_date is not None
        assert f"{data.start_date:%d.%m.%Y}" in text
        if data.end_date is not None:
            assert data.start_date < data.end_date
            assert f"{data.end_date:%d.%m.%Y}" in text
        if data.value is not None:
            whole = f"{int(data.value):,}".replace(",", " ")
            assert f"{whole},00 zł netto" in text
        assert ("automatycznemu przedłużeniu na" in text) is data.auto_renewal


def test_annexes_change_price_or_term_of_existing_contracts(today: date) -> None:
    contracts = {data.counterparty: text_of(d) for d, data in of_kind(today, "umowa_")}
    annexes = of_kind(today, "aneks_")

    for document, data in annexes:
        number = text_of(document).split("do umowy nr ")[1].split()[0]
        assert number in contracts[data.counterparty]
        assert data.auto_renewal is False

    price_change, term_change = (data for _, data in annexes)
    assert price_change.value is not None and price_change.end_date is None
    assert term_change.value is None and term_change.end_date is not None


def test_paragraphs_are_numbered_without_gaps(today: date) -> None:
    for document, _ in of_kind(today, "umowa_"):
        numbers = [int(n) for n in re.findall(r"^§ (\d+)\.", text_of(document), re.MULTILINE)]
        assert numbers == list(range(1, len(numbers) + 1)), document.file
