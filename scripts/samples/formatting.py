"""Money as it is rounded and written in the documents."""

from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def zloty(value: Decimal) -> str:
    """Format as in Polish documents, for example "1 234,56 zł"."""
    return f"{value:,.2f}".replace(",", " ").replace(".", ",") + " zł"
