"""Money is always an integer number of the currency's minor units."""

from __future__ import annotations

from tally.errors import TallyError

# ISO 4217 code -> number of minor-unit digits
CURRENCIES: dict[str, int] = {"USD": 2, "EUR": 2, "GBP": 2, "JPY": 0, "KWD": 3}


def check_currency(code: object) -> str:
    if not isinstance(code, str) or code not in CURRENCIES:
        raise TallyError(400, "invalid_currency", f"currency must be one of {sorted(CURRENCIES)}")
    return code


def check_amount(amount: object) -> int:
    # bool is an int in Python; reject it explicitly so JSON true is not 1 cent
    if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
        raise TallyError(400, "invalid_amount", "amount must be a positive integer number of minor units")
    return amount


def format_minor(amount: int, currency: str) -> str:
    """1234 USD -> '12.34'; 1234 JPY -> '1234'; -5 USD -> '-0.05'."""
    digits = CURRENCIES[currency]
    if digits == 0:
        return str(amount)
    sign = "-" if amount < 0 else ""
    whole, frac = divmod(abs(amount), 10**digits)
    return f"{sign}{whole}.{frac:0{digits}d}"
