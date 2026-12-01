"""12 contracts and 2 annexes with the traps from docs/spec.md.

Nova Studio is always the client. Contract dates are set from the last day on which
notice can be given, because that is what the 60-day alert looks at.
"""

import random
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from documind.schemas.domain import DocType
from samples.companies import Companies, Company
from samples.formatting import money, zloty
from samples.models import ContractFields, SampleDocument


@dataclass(frozen=True)
class Terms:
    """One contract. `last_notice` is in days from today; None means open-ended."""

    counterparty: str
    subject: str
    last_notice: int | None
    notice_days: int = 30
    auto_renewal: bool = False
    penalty: str = ""  # "late" or "hidden" (paragraph 9 on page 4)
    pages: int = 2


# Only the first two auto-renewing contracts fall into the 60-day alert, and stay there
# for 20 days. The other auto-renewing ones are more than 90 days ahead.
CONTRACTS = (
    Terms("Bitwise Sp. z o.o.", "utrzymanie systemu i hosting", 20, 30, True, "hidden", 4),
    Terms("ACME Sp. z o.o.", "obsługa marketingowa", 45, 60, True, "late", 3),
    Terms("Drukarnia Kaszuby S.A.", "druk materiałów reklamowych", 120, 30, True, pages=3),
    Terms("Zielone Biuro s.c.", "dostawa artykułów biurowych", 170, 30),
    Terms("Kancelaria Rubin Sp. k.", "stała obsługa prawna", None, 30),
    Terms("TransKurier Polska Sp. z o.o.", "usługi kurierskie", 150, 90, True),
    # Ends soon but does not renew: must not appear in the alert.
    Terms("Serwis Klima-Max Sp. z o.o.", "serwis klimatyzacji", 25, 14),
    Terms("Agencja Ochrony Tarcza Sp. z o.o.", "ochrona biura", 200, 30),
    Terms("NetLink Telekom S.A.", "łącze internetowe", 250, 60, True),
    Terms("Czyste Biuro Sp. z o.o.", "sprzątanie biura", 100, 14, pages=3),
    Terms("Szkolenia Horyzont Sp. z o.o.", "szkolenia zespołu", 130, 30),
    Terms("Studio Foto Lumen s.c.", "usługi fotograficzne", 80, 14),
)

GENERAL_CLAUSES = (
    "Strony zobowiązują się do zachowania w poufności informacji uzyskanych przy realizacji umowy.",
    "Zmiany umowy wymagają formy pisemnej pod rygorem nieważności.",
    "Osoby kontaktowe stron są wskazywane w korespondencji elektronicznej.",
    "Reklamacje należy zgłaszać pisemnie w terminie 14 dni od wykonania usługi.",
    "W sprawach nieuregulowanych stosuje się przepisy Kodeksu cywilnego.",
    "Spory rozstrzyga sąd właściwy dla siedziby Zamawiającego.",
)


def notice_text(days: int) -> str:
    return "3 miesiące" if days == 90 else f"{days} dni"


def contract_number(sequence: int, start: date) -> str:
    return f"UM/{sequence}/{start:%Y}"


def term_clause(terms: Terms, start: date, end: date | None) -> list[str]:
    notice = notice_text(terms.notice_days)
    if end is None:
        return [
            f"Umowa zostaje zawarta na czas nieokreślony od dnia {start:%d.%m.%Y} r.",
            f"Okres wypowiedzenia wynosi {notice}.",
        ]
    lines = [f"Umowa obowiązuje od dnia {start:%d.%m.%Y} r. do dnia {end:%d.%m.%Y} r."]
    if terms.auto_renewal:
        return [
            *lines,
            "Po tym okresie umowa ulega automatycznemu przedłużeniu na kolejne 12 miesięcy,",
            f"chyba że strona złoży wypowiedzenie na {notice} przed końcem okresu.",
        ]
    return [
        *lines,
        "Umowa nie przedłuża się po tym terminie.",
        f"Okres wypowiedzenia wynosi {notice}.",
    ]


def contract_pages(
    terms: Terms,
    number: str,
    vendor: Company,
    buyer: Company,
    start: date,
    end: date | None,
    value: Decimal | None,
    fee: Decimal,
) -> list[str]:
    price = (
        [f"Wynagrodzenie miesięczne wynosi {zloty(fee)} netto."]
        if value is None
        else [f"Łączne wynagrodzenie w okresie umowy wynosi {zloty(value)} netto."]
    )
    first = [
        f"UMOWA nr {number}",
        f"zawarta w dniu {start:%d.%m.%Y} r. pomiędzy:",
        f"{buyer.name}, {buyer.address}, NIP {buyer.nip}, zwaną dalej Zamawiającym,",
        f"a {vendor.name}, {vendor.address}, NIP {vendor.nip}, zwaną dalej Wykonawcą.",
        "",
        "§ 1. Przedmiot umowy",
        f"Przedmiotem umowy jest {terms.subject}.",
        "",
        "§ 2. Czas trwania umowy",
        *term_clause(terms, start, end),
    ]
    second = [
        "§ 3. Wynagrodzenie",
        *price,
        "",
        "§ 4. Warunki płatności",
        "Termin płatności faktury wynosi 14 dni od dnia jej doręczenia.",
        "Płatność następuje przelewem na rachunek wskazany na fakturze.",
    ]
    late = [
        "§ 6. Opóźnienia",
        "Wykonawca zapłaci 0,5% wynagrodzenia miesięcznego za każdy dzień opóźnienia,",
        "nie więcej niż 20% tego wynagrodzenia.",
    ]
    general = ["§ 5. Postanowienia ogólne", *GENERAL_CLAUSES[:3]]
    if terms.pages == 2:
        return ["\n".join(first), "\n".join([*second, "", *general, *GENERAL_CLAUSES[3:]])]

    third = [*general, "", *(late if terms.penalty == "late" else GENERAL_CLAUSES[3:])]
    if terms.pages == 3:
        return ["\n".join(page) for page in (first, second, third)]

    hidden = [
        "§ 9. Kary umowne",
        "Za przekroczenie czasu usunięcia awarii Wykonawca zapłaci karę umowną",
        "w wysokości 2% wynagrodzenia miesięcznego za każdy dzień opóźnienia.",
        "",
        "§ 10. Postanowienia końcowe",
        *GENERAL_CLAUSES[4:],
    ]
    third = [
        *general,
        "",
        "§ 6. Reklamacje",
        GENERAL_CLAUSES[3],
        "",
        "§ 7. Odpowiedzialność",
        "Wykonawca odpowiada za szkody wyrządzone z jego winy umyślnej lub rażącego niedbalstwa.",
        "",
        "§ 8. Dane osobowe",
        "Strony przetwarzają dane osób kontaktowych wyłącznie w celu realizacji umowy.",
    ]
    return ["\n".join(page) for page in (first, second, third, hidden)]


def contract(
    sequence: int, terms: Terms, rng: random.Random, companies: Companies, today: date
) -> SampleDocument:
    vendor = companies.domestic[terms.counterparty]
    if terms.last_notice is None:
        start, end = today - timedelta(days=400), None
    else:
        end = today + timedelta(days=terms.last_notice + terms.notice_days)
        start = end - timedelta(days=729)
    fee = Decimal(rng.randrange(5, 80) * 100)
    value = None if end is None else money(fee * 24)
    number = contract_number(sequence, start)
    return SampleDocument(
        file=f"umowa_{sequence:03}.pdf",
        doc_type=DocType.CONTRACT,
        pages=contract_pages(terms, number, vendor, companies.buyer, start, end, value, fee),
        data=ContractFields(
            counterparty=vendor.name,
            counterparty_nip=vendor.nip,
            subject=terms.subject,
            start_date=start,
            end_date=end,
            notice_period_days=terms.notice_days,
            auto_renewal=terms.auto_renewal,
            value=value,
            currency="PLN",
        ),
    )


def annex(
    sequence: int,
    number: str,
    original: ContractFields,
    companies: Companies,
    today: date,
    new_value: Decimal | None = None,
    new_end: date | None = None,
) -> SampleDocument:
    """An annex states only what it changes; the other expected fields stay empty."""
    vendor = companies.domestic[original.counterparty]
    effective = today - timedelta(days=30 * sequence)
    if new_value is not None:
        subject = "zmiana wynagrodzenia"
        change = f"Łączne wynagrodzenie w okresie umowy wynosi {zloty(new_value)} netto."
    else:
        subject = "zmiana okresu obowiązywania"
        change = f"Umowa obowiązuje do dnia {new_end:%d.%m.%Y} r."
    lines = [
        f"ANEKS nr 1 do umowy nr {number}",
        f"zawarty w dniu {effective:%d.%m.%Y} r. pomiędzy:",
        f"{companies.buyer.name}, NIP {companies.buyer.nip}",
        f"a {vendor.name}, NIP {vendor.nip}",
        "",
        f"Przedmiot aneksu: {subject}.",
        change,
        "Pozostałe postanowienia umowy pozostają bez zmian.",
    ]
    return SampleDocument(
        file=f"aneks_{sequence:03}.pdf",
        doc_type=DocType.CONTRACT,
        pages=["\n".join(lines)],
        data=ContractFields(
            counterparty=vendor.name,
            counterparty_nip=vendor.nip,
            subject=subject,
            start_date=effective,
            end_date=new_end,
            notice_period_days=None,
            auto_renewal=False,
            value=new_value,
            currency="PLN",
        ),
    )


def numbered_fields(sequence: int, document: SampleDocument) -> tuple[str, ContractFields]:
    data = document.data
    if not isinstance(data, ContractFields) or data.start_date is None:
        raise TypeError(document.file)
    return contract_number(sequence, data.start_date), data


def build_contracts(rng: random.Random, companies: Companies, today: date) -> list[SampleDocument]:
    contracts = [
        contract(sequence, terms, rng, companies, today)
        for sequence, terms in enumerate(CONTRACTS, start=1)
    ]
    # New price for the courier contract (6), new end date for the security contract (8).
    courier_number, courier = numbered_fields(6, contracts[5])
    security_number, security = numbered_fields(8, contracts[7])
    if courier.value is None or security.end_date is None:
        raise ValueError("annexed contracts need a value and an end date")
    new_value = money(courier.value * Decimal("1.1"))
    new_end = security.end_date + timedelta(days=180)
    return [
        *contracts,
        annex(1, courier_number, courier, companies, today, new_value=new_value),
        annex(2, security_number, security, companies, today, new_end=new_end),
    ]
