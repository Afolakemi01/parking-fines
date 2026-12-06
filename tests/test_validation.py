from decimal import Decimal

import pytest

from parking_fines.validation import ValidFine, validation


def test_valid_unpaid_fine():
    record = {
        "pcn_id": "PCN001",
        "issued": "2026-11-10",
        "zone": " town centre ",
        "charge": {"amount": "50.00", "band": "A"},
        "payment": None,
    }

    seen = set()

    result = validation(record, seen)

    assert isinstance(result, ValidFine)
    assert result.pcn_id == "PCN001"
    assert result.zone == "Town Centre"
    assert result.charge == Decimal("50.00")
    assert result.paid_amount is None


def test_payment_before_issue_date():
    record = {
        "pcn_id": "PCN002",
        "issued": "2026-11-15",
        "zone": "Station",
        "charge": {"amount": "50.00", "band": "A"},
        "payment": {"amount": "50.00", "paid_on": "2026-11-10"},
    }

    seen = set()

    with pytest.raises(ValueError, match="invalid payment date"):
        validation(record, seen)


def test_missing_charge_amount():
    record = {
        "pcn_id": "PCN003",
        "issued": "2026-11-15",
        "zone": "Station",
        "charge": {"band": "A"},
        "payment": None,
    }

    seen = set()

    with pytest.raises(ValueError, match="invalid charge"):
        validation(record, seen)
