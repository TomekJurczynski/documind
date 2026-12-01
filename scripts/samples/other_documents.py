"""4 offers and 2 other documents: nothing is extracted from them.

Offers use the vocabulary of contracts on purpose, to make classification harder. Their
authors have no contract or invoice, so they cannot compete with those in search.
"""

import random
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from documind.schemas.domain import DocType
from samples.companies import Companies
from samples.formatting import zloty
from samples.models import SampleDocument
from samples.nip import generate_nip


@dataclass(frozen=True)
class Offer:
    vendor: str
    subject: str
    condition: str
    notice_days: int
    pages: int = 1


OFFERS = (
    Offer(
        "Meble Modrzew Sp. z o.o.",
        "dostawa i montaż mebli biurowych",
        "Montaż wykonujemy w ciągu 21 dni od podpisania umowy.",
        14,
    ),
    Offer(
        "Fotowoltaika Słonecznik S.A.",
        "instalacja fotowoltaiczna na dachu biura",
        "Na instalację udzielamy gwarancji na okres 10 lat.",
        30,
        pages=2,
    ),
    Offer(
        "Catering Smaczny Kąt s.c.",
        "obiady dla pracowników biura",
        "Minimalne zamówienie to 10 porcji dziennie.",
        7,
    ),
    Offer(
        "Eventy Pryzmat Sp. z o.o.",
        "organizacja wyjazdu integracyjnego",
        "Rezerwacja terminu wymaga zaliczki w wysokości 30% ceny.",
        21,
        pages=2,
    ),
)

WORK_RULES = (
    (
        "REGULAMIN PRACY ZDALNEJ",
        "",
        "§ 1. Postanowienia ogólne",
        "Regulamin określa zasady wykonywania pracy poza biurem.",
        "§ 2. Wymiar pracy zdalnej",
        "Pracownik może pracować zdalnie do 3 dni w tygodniu po uzgodnieniu z przełożonym.",
        "§ 3. Godziny dostępności",
        "Pracownik jest dostępny dla zespołu w godzinach od 9:00 do 15:00.",
    ),
    (
        "§ 4. Sprzęt służbowy",
        "Pracownik korzysta wyłącznie ze sprzętu przekazanego przez pracodawcę.",
        "Kradzież lub utratę sprzętu należy zgłosić w ciągu 24 godzin.",
        "§ 5. Bezpieczeństwo informacji",
        "Dokumentów firmowych nie wolno zapisywać na prywatnych nośnikach.",
    ),
)


def offer(
    sequence: int, plan: Offer, rng: random.Random, companies: Companies, today: date
) -> SampleDocument:
    issued = today - timedelta(days=7 * sequence)
    price = Decimal(rng.randrange(20, 400) * 100)
    first = [
        f"OFERTA HANDLOWA nr OF/{sequence}/{issued:%Y}",
        f"z dnia {issued:%d.%m.%Y} r.",
        f"Wykonawca: {plan.vendor}, NIP {generate_nip(rng)}",
        f"Zamawiający: {companies.buyer.name}",
        "",
        "Przedmiot oferty",
        f"Przedmiotem oferty jest {plan.subject}.",
        plan.condition,
    ]
    terms = [
        "Warunki współpracy",
        f"Wynagrodzenie za realizację wynosi {zloty(price)} netto.",
        "Termin płatności faktury: 7 dni od dnia jej wystawienia.",
        f"Proponowana umowa przewiduje okres wypowiedzenia {plan.notice_days} dni.",
        f"Oferta jest ważna do dnia {issued + timedelta(days=60):%d.%m.%Y} r.",
        "Oferta nie stanowi umowy; strony zawrą ją w formie pisemnej.",
    ]
    if plan.pages == 1:
        pages = ["\n".join([*first, "", *terms])]
    else:
        pages = ["\n".join(first), "\n".join(terms)]
    return SampleDocument(
        file=f"oferta_{sequence:03}.pdf", doc_type=DocType.OFFER, pages=pages, data=None
    )


def meeting_note(companies: Companies, today: date) -> list[str]:
    held = today - timedelta(days=3)
    lines = [
        f"NOTATKA ZE SPOTKANIA ZESPOŁU z dnia {held:%d.%m.%Y} r.",
        f"{companies.buyer.name}",
        "Obecni: Anna, Marek, Ola.",
        "",
        "Ustalenia:",
        "1. Ola przygotuje harmonogram kampanii wiosennej do końca tygodnia.",
        "2. Marek sprawdzi, ilu licencji na program graficzny brakuje.",
        "3. Anna zamówi wizytówki dla działu sprzedaży.",
        "",
        "Następne spotkanie za dwa tygodnie.",
    ]
    return ["\n".join(lines)]


def build_other_documents(
    rng: random.Random, companies: Companies, today: date
) -> list[SampleDocument]:
    offers = [
        offer(sequence, plan, rng, companies, today)
        for sequence, plan in enumerate(OFFERS, start=1)
    ]
    rules = SampleDocument(
        file="regulamin_001.pdf",
        doc_type=DocType.OTHER,
        pages=["\n".join(page) for page in WORK_RULES],
        data=None,
    )
    note = SampleDocument(
        file="notatka_001.pdf",
        doc_type=DocType.OTHER,
        pages=meeting_note(companies, today),
        data=None,
    )
    return [*offers, rules, note]
