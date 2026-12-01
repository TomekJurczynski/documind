"""15 retrieval questions and 10 agent questions with answers computed from the data.

Retrieval questions skip the scanned documents and their originals: both hold the same
text, so there would be two right answers.
"""

from collections.abc import Iterable
from datetime import date, timedelta
from decimal import Decimal

from samples.models import (
    AgentQuestion,
    ContractFields,
    InvoiceFields,
    RagQuestion,
    SampleDocument,
)

ALERT_DAYS = 60


def page_of(document: SampleDocument, marker: str) -> int:
    """Number (from 1) of the only page that contains `marker`."""
    found = [number for number, page in enumerate(document.pages, start=1) if marker in page]
    if len(found) != 1:
        raise ValueError(f"{document.file}: {marker!r} must be on exactly one page, got {found}")
    return found[0]


def build_rag_questions(documents: list[SampleDocument]) -> list[RagQuestion]:
    by_file = {document.file: document for document in documents}

    def number_of(file: str) -> str:
        data = by_file[file].data
        if not isinstance(data, InvoiceFields):
            raise TypeError(file)
        return data.number

    # (question, file, text found only on the page with the answer)
    asked = [
        ("Jaka jest kara za opóźnienie w umowie z Bitwise?", "umowa_001.pdf", "§ 9. Kary umowne"),
        (
            "Za jakie szkody odpowiada wykonawca w umowie z Bitwise?",
            "umowa_001.pdf",
            "§ 7. Odpowiedzialność",
        ),
        (
            "Ile procent wynagrodzenia płaci ACME za każdy dzień opóźnienia według umowy?",
            "umowa_002.pdf",
            "§ 6. Opóźnienia",
        ),
        (
            "Jaki jest termin płatności faktury w umowie z Drukarnia Kaszuby?",
            "umowa_003.pdf",
            "Termin płatności faktury wynosi",
        ),
        (
            "Na jaki czas zawarto umowę z Kancelaria Rubin?",
            "umowa_005.pdf",
            "na czas nieokreślony",
        ),
        (
            "Jaki jest okres wypowiedzenia umowy na usługi kurierskie z TransKurier?",
            "umowa_006.pdf",
            "3 miesiące",
        ),
        (
            "Na jaką kwotę aneks do umowy z TransKurier zmienił wynagrodzenie?",
            "aneks_001.pdf",
            "Łączne wynagrodzenie",
        ),
        (
            "Do kiedy po aneksie obowiązuje umowa z Agencją Ochrony Tarcza?",
            "aneks_002.pdf",
            "Umowa obowiązuje do dnia",
        ),
        (
            "Ile wynosi łączne wynagrodzenie w umowie z NetLink Telekom?",
            "umowa_009.pdf",
            "Łączne wynagrodzenie",
        ),
        *(
            (f"Znajdź fakturę {number_of(file)}.", file, number_of(file))
            for file in ("faktura_004.pdf", "faktura_017.pdf")
        ),
        (
            "Do kiedy ważna jest oferta firmy Meble Modrzew?",
            "oferta_001.pdf",
            "Oferta jest ważna do",
        ),
        (
            "Jak długą gwarancję na instalację daje Fotowoltaika Słonecznik?",
            "oferta_002.pdf",
            "gwarancji",
        ),
        (
            "W jakim czasie trzeba zgłosić utratę sprzętu przy pracy zdalnej?",
            "regulamin_001.pdf",
            "utratę sprzętu",
        ),
        (
            "Kto ma przygotować harmonogram kampanii wiosennej?",
            "notatka_001.pdf",
            "harmonogram kampanii",
        ),
    ]
    return [
        RagQuestion(
            question=question, expected_file=file, expected_page=page_of(by_file[file], marker)
        )
        for question, file, marker in asked
    ]


def gross_total(invoices: Iterable[InvoiceFields]) -> str:
    found = list(invoices)
    if not found or len({invoice.currency for invoice in found}) != 1:
        raise ValueError("a sum needs at least one invoice and a single currency")
    return f"{sum((invoice.gross for invoice in found), Decimal(0)):.2f}"


def contracts_to_terminate(contracts: list[ContractFields], today: date) -> list[str]:
    """The rule from docs/spec.md: auto-renewal and the last day for notice is close."""
    names = []
    for data in contracts:
        if not data.auto_renewal or data.end_date is None or data.notice_period_days is None:
            continue
        last_day = data.end_date - timedelta(days=data.notice_period_days)
        if today <= last_day <= today + timedelta(days=ALERT_DAYS):
            names.append(data.counterparty)
    return names


def build_agent_questions(documents: list[SampleDocument], today: date) -> list[AgentQuestion]:
    # Documents held for review are not saved, so the agent never sees them. Scans are
    # saved like any other file; they belong to vendors that no question asks about.
    saved = [document.data for document in documents if not document.expect_review]
    invoices = [data for data in saved if isinstance(data, InvoiceFields)]
    contracts = [data for data in saved if isinstance(data, ContractFields)]

    def from_vendor(name: str) -> list[InvoiceFields]:
        return [invoice for invoice in invoices if invoice.seller_name == name]

    def contract_of(name: str) -> ContractFields:
        # The first row is the contract itself; its annexes come after all contracts.
        return next(data for data in contracts if data.counterparty == name)

    overdue = [i for i in invoices if i.due_date and i.due_date < today and not i.paid]
    bitwise_paid = [i for i in from_vendor("Bitwise Sp. z o.o.") if i.paid]
    year = max(invoice.issue_date.year for invoice in bitwise_paid)
    netlink = contract_of("NetLink Telekom S.A.")
    courier = contract_of("TransKurier Polska Sp. z o.o.")

    numbers = [
        (
            f"Jaka jest suma brutto opłaconych faktur od Bitwise wystawionych w {year} roku?",
            gross_total(i for i in bitwise_paid if i.issue_date.year == year),
        ),
        (
            "Ile faktur jest po terminie płatności i nie zostało w pełni opłaconych "
            "(ze wszystkich dat wystawienia)?",
            str(len(overdue)),
        ),
        (
            "Jaka jest suma brutto w PLN wszystkich nieopłaconych faktur po terminie płatności "
            "(ze wszystkich dat wystawienia)?",
            gross_total(overdue),
        ),
        (
            "Jaka jest suma brutto w PLN wszystkich faktur od ACME, opłaconych i nieopłaconych, "
            "ze wszystkich dat?",
            gross_total(from_vendor("ACME Sp. z o.o.")),
        ),
        (
            "Jaka jest suma brutto w USD wszystkich faktur od CloudNine, opłaconych i "
            "nieopłaconych, ze wszystkich dat, bez przeliczania na złote?",
            gross_total(from_vendor("CloudNine Inc.")),
        ),
        (
            "Jaka jest suma brutto nieopłaconych faktur w EUR, ze wszystkich dat, także tych "
            "przed terminem płatności?",
            gross_total(i for i in invoices if i.currency == "EUR" and not i.paid),
        ),
        (
            "Jaka jest łączna wartość netto w PLN umowy z NetLink Telekom za cały okres "
            "jej obowiązywania?",
            f"{netlink.value:.2f}",
        ),
        (
            "Ile dni wynosi okres wypowiedzenia umowy z TransKurier (1 miesiąc = 30 dni)?",
            str(courier.notice_period_days),
        ),
    ]
    lists = [
        (
            "Podaj numery wszystkich nieopłaconych faktur po terminie płatności "
            "(ze wszystkich dat wystawienia).",
            [invoice.number for invoice in overdue],
        ),
        (
            "Z którymi kontrahentami mamy umowy z automatycznym przedłużeniem, w których "
            f"ostatni dzień na wypowiedzenie przypada od dziś do {ALERT_DAYS} dni włącznie?",
            contracts_to_terminate(contracts, today),
        ),
    ]
    return [
        *(
            AgentQuestion(question=q, expected_answer=a, match="number", today=today)
            for q, a in numbers
        ),
        *(
            AgentQuestion(question=q, expected_answer=a, match="list", today=today)
            for q, a in lists
        ),
    ]
