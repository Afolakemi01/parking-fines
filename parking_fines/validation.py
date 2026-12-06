from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

ALLOWED_ZONES = {"Town Centre", "Station", "Hospital", "Retail Park"}
REPORTING_START = date(2026, 11, 1)
REPORTING_END = date(2026, 11, 30)
ALLOWED_CHARGES = {Decimal("50.00"), Decimal("70.00")}


@dataclass
class ValidFine:
    pcn_id: str
    zone: str
    charge: Decimal
    paid_amount: Decimal | None


def check_pcn_id(record: dict, seen: set[str]) -> str:
    pcn_id = record.get("pcn_id")
    if pcn_id is None or pcn_id.strip() == "":
        raise ValueError("missing pcn_id")

    pcn_id = pcn_id.strip()
    if pcn_id in seen:
        raise ValueError("duplicate pcn_id")

    seen.add(pcn_id)
    return pcn_id


def parse_issued(record: dict) -> date:
    try:
        issued = datetime.strptime(record.get("issued"), "%Y-%m-%d").date()
    except (ValueError, TypeError):
        raise ValueError("invalid issued date")

    if issued < REPORTING_START or issued > REPORTING_END:
        raise ValueError("outside reporting month")
    return issued


def check_zone(record: dict) -> str:
    zone = record.get("zone")
    if zone is None or zone.strip() == "":
        raise ValueError("missing zone")

    zone = zone.strip().title()
    if zone not in ALLOWED_ZONES:
        raise ValueError("unknown zone")
    return zone


def parse_charge(record: dict) -> Decimal:
    try:
        charge = Decimal(record["charge"]["amount"])
    except (InvalidOperation, TypeError, KeyError):
        raise ValueError("invalid charge")

    if charge not in ALLOWED_CHARGES:
        raise ValueError("invalid charge")
    return charge


def parse_payment(record: dict, charge: Decimal, issued: date) -> Decimal | None:
    payment = record.get("payment")
    if payment is None:
        return None

    try:
        paid_amount = Decimal(payment["amount"])
    except (InvalidOperation, TypeError, KeyError):
        raise ValueError("invalid payment amount")

    if paid_amount <= 0 or paid_amount > charge:
        raise ValueError("invalid payment amount")

    try:
        paid_on = datetime.strptime(payment["paid_on"], "%Y-%m-%d").date()
    except (ValueError, TypeError, KeyError):
        raise ValueError("invalid payment date")

    if paid_on < issued:
        raise ValueError("invalid payment date")
    return paid_amount


def validation(record: dict, seen: set[str]) -> ValidFine:
    pcn_id = check_pcn_id(record, seen)
    issued = parse_issued(record)
    zone = check_zone(record)
    charge = parse_charge(record)
    paid_amount = parse_payment(record, charge, issued)

    return ValidFine(pcn_id=pcn_id, zone=zone, charge=charge, paid_amount=paid_amount)
