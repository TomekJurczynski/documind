import re
from datetime import date
from decimal import Decimal

import pytest

from samples.dataset import build_documents
from samples.models import AgentQuestion, ContractFields, InvoiceFields, SampleDocument
from samples.questions import build_agent_questions, build_rag_questions, page_of

# 2026-03-25: the two paid Bitwise invoices were issued in different years.
DATES = [date(2026, 1, 1), date(2026, 3, 25), date(2028, 2, 29), date(2026, 12, 31)]
SCANNED = {"faktura_011.pdf", "umowa_004.pdf", "faktura_011_skan.pdf", "umowa_004_skan.pdf"}


@pytest.fixture(params=DATES, ids=str)
def today(request: pytest.FixtureRequest) -> date:
    value: date = request.param
    return value


@pytest.fixture
def documents(today: date) -> list[SampleDocument]:
    return build_documents(seed=42, today=today)


@pytest.fixture
def questions(documents: list[SampleDocument], today: date) -> list[AgentQuestion]:
    return build_agent_questions(documents, today)


def invoices(documents: list[SampleDocument]) -> list[InvoiceFields]:
    """What the agent can see: documents held for review are not saved."""
    return [d.data for d in documents if isinstance(d.data, InvoiceFields) and not d.expect_review]


def contract_with(documents: list[SampleDocument], name: str) -> ContractFields:
    return next(
        d.data
        for d in documents
        if d.file.startswith("umowa_")
        and isinstance(d.data, ContractFields)
        and d.data.counterparty.startswith(name)
    )


def only(questions: list[AgentQuestion], *words: str) -> AgentQuestion:
    found = [q for q in questions if all(word in q.question for word in words)]
    assert len(found) == 1, words
    return found[0]


def total(found: list[InvoiceFields]) -> str:
    assert found
    return f"{sum((i.gross for i in found), Decimal(0)):.2f}"


def test_there_are_15_rag_questions_about_existing_pages(
    documents: list[SampleDocument],
) -> None:
    found = build_rag_questions(documents)
    pages = {d.file: len(d.pages) for d in documents}

    assert len(found) == 15
    assert len({q.question for q in found}) == 15
    for q in found:
        assert 1 <= q.expected_page <= pages[q.expected_file], q.question
        assert q.expected_file not in SCANNED, q.question


def test_rag_asks_about_the_hidden_penalty_on_page_4(documents: list[SampleDocument]) -> None:
    found = [q for q in build_rag_questions(documents) if "kara za opóźnienie" in q.question]

    assert len(found) == 1 and "Bitwise" in found[0].question
    assert (found[0].expected_file, found[0].expected_page) == ("umowa_001.pdf", 4)


def test_rag_asks_for_invoices_by_number(documents: list[SampleDocument]) -> None:
    by_file = {d.file: d.data for d in documents}
    asked = [q for q in build_rag_questions(documents) if q.expected_file.startswith("faktura_")]

    assert asked
    for q in asked:
        data = by_file[q.expected_file]
        assert isinstance(data, InvoiceFields)
        assert data.number in q.question


def test_page_of_rejects_text_that_is_not_on_exactly_one_page(
    documents: list[SampleDocument],
) -> None:
    contract = next(d for d in documents if d.file == "umowa_001.pdf")

    assert page_of(contract, "§ 9. Kary umowne") == 4
    for marker in ("tego nie ma w umowie", "§"):
        with pytest.raises(ValueError, match="exactly one page"):
            page_of(contract, marker)


def test_agent_questions_carry_the_date_and_match_type(
    questions: list[AgentQuestion], today: date
) -> None:
    assert len(questions) == 10
    assert len({q.question for q in questions}) == 10
    assert all(q.today == today for q in questions)
    assert [q.match for q in questions].count("list") == 2
    for q in questions:
        assert isinstance(q.expected_answer, list) is (q.match == "list")


def test_paid_bitwise_sum_covers_the_year_named_in_the_question(
    documents: list[SampleDocument], questions: list[AgentQuestion]
) -> None:
    question = only(questions, "Bitwise", "opłaconych")
    year = int(re.findall(r"\b20\d\d\b", question.question)[0])
    paid = [
        i
        for i in invoices(documents)
        if i.seller_name.startswith("Bitwise") and i.paid and i.issue_date.year == year
    ]

    assert "brutto" in question.question
    assert question.expected_answer == total(paid)


def test_invoice_answers_are_computed_from_the_data(
    documents: list[SampleDocument], questions: list[AgentQuestion], today: date
) -> None:
    found = invoices(documents)
    overdue = [i for i in found if i.due_date and i.due_date < today and not i.paid]
    acme = [i for i in found if i.seller_name.startswith("ACME")]
    cloud = [i for i in found if i.seller_name.startswith("CloudNine")]
    euro = [i for i in found if i.currency == "EUR" and not i.paid]

    assert only(questions, "Ile faktur", "po terminie").expected_answer == "3"
    assert only(questions, "suma", "po terminie").expected_answer == total(overdue)
    assert only(questions, "ACME").expected_answer == total(acme)
    assert only(questions, "CloudNine", "USD").expected_answer == total(cloud)
    assert only(questions, "EUR").expected_answer == total(euro)
    assert only(questions, "numery", "po terminie").expected_answer == [i.number for i in overdue]


def test_contract_answers_are_computed_from_the_data(
    documents: list[SampleDocument], questions: list[AgentQuestion]
) -> None:
    value = contract_with(documents, "NetLink").value

    assert only(questions, "NetLink", "netto").expected_answer == f"{value:.2f}"
    assert only(questions, "TransKurier").expected_answer == "90"
    assert only(questions, "60 dni").expected_answer == [
        contract_with(documents, "Bitwise").counterparty,
        contract_with(documents, "ACME").counterparty,
    ]


def test_unpaid_amounts_equal_gross_because_nothing_was_paid(
    documents: list[SampleDocument], today: date
) -> None:
    texts = {
        d.data.number: "\n".join(d.pages) for d in documents if isinstance(d.data, InvoiceFields)
    }
    for i in invoices(documents):
        if i.paid:
            continue
        if i.currency == "EUR":
            assert "Amount paid: 0.00 EUR" in texts[i.number]
        elif i.due_date and i.due_date < today:
            assert "Zapłacono: 0,00 zł" in texts[i.number]


@pytest.mark.parametrize(
    ("match", "value"), [("number", ["1"]), ("list", "1")], ids=["number-list", "list-text"]
)
def test_answer_shape_must_follow_match(match: str, value: str | list[str]) -> None:
    with pytest.raises(ValueError, match="expected_answer"):
        AgentQuestion.model_validate(
            {"question": "?", "expected_answer": value, "match": match, "today": "2026-01-01"}
        )
