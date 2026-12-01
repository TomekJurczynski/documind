"""14 domestic and 4 foreign invoices with the traps from docs/spec.md."""

import random
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from documind.schemas.domain import DocType
from samples.companies import Companies, Company
from samples.formatting import money, zloty
from samples.models import InvoiceFields, SampleDocument

VAT_RATE = Decimal("0.23")
SERVICES = (
    "Hosting i utrzymanie serwera",
    "Prace programistyczne",
    "Projekt graficzny",
    "Druk materiałów reklamowych",
    "Artykuły biurowe",
    "Konsultacje prawne",
)
FOREIGN_SERVICES = ("Cloud subscription", "API usage", "Managed hosting")


@dataclass(frozen=True)
class Plan:
    """What makes one invoice special; `due` is in days from today."""

    vendor: str
    due: int
    paid_share: str = "1"
    bad_nip: bool = False
    bad_sum: bool = False
    correction: bool = False


# Only the first three rows are overdue and unpaid. Unpaid invoices that are not yet
# due stay at least 30 days ahead, so the set does not change for a month.
DOMESTIC = (
    Plan("Bitwise Sp. z o.o.", -40, paid_share="0"),
    Plan("ACME Sp. z o.o.", -20, paid_share="0"),
    Plan("Drukarnia Kaszuby S.A.", -5, paid_share="0"),
    Plan("Bitwise Sp. z o.o.", -90),
    Plan("Bitwise Sp. z o.o.", -60),
    Plan("Bitwise Sp. z o.o.", 45, paid_share="0"),
    Plan("ACME Sp. z o.o.", -75),
    Plan("ACME Sp. z o.o.", 35, paid_share="0.4"),
    Plan("Zielone Biuro s.c.", -30),
    Plan("Zielone Biuro s.c.", 30, paid_share="0"),
    Plan("Kancelaria Rubin Sp. k.", -15),
    Plan("Drukarnia Kaszuby S.A.", -50, bad_nip=True),
    Plan("Kancelaria Rubin Sp. k.", -35, bad_sum=True),
    Plan("Drukarnia Kaszuby S.A.", -10, correction=True),
)
# (vendor index, due, paid share)
FOREIGN = ((0, -45, "1"), (0, -15, "1"), (1, -25, "1"), (1, 40, "0"))


def split_payment(gross: Decimal, share: str) -> tuple[Decimal, Decimal]:
    paid = money(gross * Decimal(share))
    return paid, gross - paid


def domestic_invoice(
    sequence: int, plan: Plan, rng: random.Random, companies: Companies, today: date
) -> SampleDocument:
    vendor = companies.domestic[plan.vendor]
    buyer = companies.buyer
    seller_nip = vendor.nip or ""
    if plan.bad_nip:
        seller_nip = seller_nip[:9] + str((int(seller_nip[9]) + 1) % 10)

    due_date = today + timedelta(days=plan.due)
    issue_date = due_date - timedelta(days=14 if plan.due < 14 else plan.due + 3)
    net = money(Decimal(rng.randrange(20_000, 900_000)) / 100)
    if plan.correction:
        net = -money(net / 10)
    vat = money(net * VAT_RATE)
    gross = net + vat + (Decimal("100.00") if plan.bad_sum else Decimal("0"))
    if plan.correction:
        # The seller owes the difference back; the buyer has nothing left to pay.
        settlement, remaining = f"Kwota do zwrotu: {zloty(-gross)}", Decimal("0.00")
    else:
        paid_amount, remaining = split_payment(gross, plan.paid_share)
        settlement = f"Zapłacono: {zloty(paid_amount)}"
    number = f"FV/{sequence}/{issue_date:%m/%Y}"
    title = "FAKTURA KORYGUJĄCA" if plan.correction else "FAKTURA VAT"
    reason = ["Powód korekty: rabat udzielony po sprzedaży"] if plan.correction else []

    lines = [
        f"{title} nr {number}",
        f"Data wystawienia: {issue_date:%d.%m.%Y}",
        f"Termin płatności: {due_date:%d.%m.%Y}",
        "",
        f"Sprzedawca: {vendor.name}",
        vendor.address,
        f"NIP: {seller_nip}",
        "",
        f"Nabywca: {buyer.name}",
        buyer.address,
        f"NIP: {buyer.nip}",
        "",
        f"Usługa: {rng.choice(SERVICES)}",
        *reason,
        f"Wartość netto: {zloty(net)}",
        f"VAT 23%: {zloty(vat)}",
        f"Wartość brutto: {zloty(gross)}",
        "",
        settlement,
        f"Pozostało do zapłaty: {zloty(remaining)}",
    ]
    return SampleDocument(
        file=f"faktura_{sequence:03}.pdf",
        doc_type=DocType.INVOICE,
        pages=["\n".join(lines)],
        data=InvoiceFields(
            number=number,
            seller_name=vendor.name,
            seller_nip=seller_nip,
            buyer_nip=buyer.nip,
            issue_date=issue_date,
            due_date=due_date,
            net=net,
            vat=vat,
            gross=gross,
            currency="PLN",
            paid=remaining == 0,
        ),
        expect_review=plan.bad_nip or plan.bad_sum,
    )


def foreign_invoice(
    sequence: int,
    vendor: Company,
    due: int,
    share: str,
    rng: random.Random,
    companies: Companies,
    today: date,
) -> SampleDocument:
    currency = vendor.currency
    due_date = today + timedelta(days=due)
    issue_date = due_date - timedelta(days=14 if due < 14 else due + 3)
    # Reverse charge: the foreign seller does not add VAT.
    gross = money(Decimal(rng.randrange(1_000, 200_000)) / 100)
    paid_amount, remaining = split_payment(gross, share)
    number = f"INV-{issue_date:%Y}-{sequence:04}"

    lines = [
        f"INVOICE {number}",
        f"Invoice date: {issue_date:%m/%d/%Y}",
        f"Due date: {due_date:%m/%d/%Y}",
        "",
        f"From: {vendor.name}",
        vendor.address,
        "",
        f"Bill to: {companies.buyer.name}",
        companies.buyer.address,
        f"VAT ID: PL{companies.buyer.nip}",
        "",
        f"Item: {rng.choice(FOREIGN_SERVICES)}",
        f"Subtotal: {gross:,.2f} {currency}",
        f"VAT (reverse charge): 0.00 {currency}",
        f"Total: {gross:,.2f} {currency}",
        "",
        f"Amount paid: {paid_amount:,.2f} {currency}",
        f"Amount due: {remaining:,.2f} {currency}",
    ]
    return SampleDocument(
        file=f"faktura_{sequence:03}.pdf",
        doc_type=DocType.INVOICE,
        pages=["\n".join(lines)],
        data=InvoiceFields(
            number=number,
            seller_name=vendor.name,
            seller_nip=None,
            buyer_nip=companies.buyer.nip,
            issue_date=issue_date,
            due_date=due_date,
            net=gross,
            vat=Decimal("0.00"),
            gross=gross,
            currency=currency,
            paid=remaining == 0,
        ),
    )


def build_invoices(rng: random.Random, companies: Companies, today: date) -> list[SampleDocument]:
    domestic = [
        domestic_invoice(sequence, plan, rng, companies, today)
        for sequence, plan in enumerate(DOMESTIC, start=1)
    ]
    foreign = [
        foreign_invoice(sequence, companies.foreign[vendor], due, share, rng, companies, today)
        for sequence, (vendor, due, share) in enumerate(FOREIGN, start=len(DOMESTIC) + 1)
    ]
    return domestic + foreign
