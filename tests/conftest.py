from pathlib import Path

import pytest

from geofraud.loading import (
    load_customers,
    load_ip_intel,
    load_location_reference,
    load_rules,
    load_transactions,
)
from geofraud.models import (
    Customer,
    IpIntel,
    LocationReference,
    RuleDefinition,
    Transaction,
)


@pytest.fixture(scope="session")
def transactions() -> tuple[Transaction, ...]:
    return load_transactions()


@pytest.fixture(scope="session")
def customers() -> tuple[Customer, ...]:
    return load_customers()


@pytest.fixture(scope="session")
def rules() -> tuple[RuleDefinition, ...]:
    return load_rules()


@pytest.fixture(scope="session")
def ip_intel() -> tuple[IpIntel, ...]:
    return load_ip_intel()


@pytest.fixture(scope="session")
def locations() -> tuple[LocationReference, ...]:
    return load_location_reference()


@pytest.fixture(scope="session")
def data_dir() -> Path:
    return Path(__file__).resolve().parents[1] / "data"
