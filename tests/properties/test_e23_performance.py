"""A single record must not scale with unrelated portfolio rows."""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from tests.factories import make_manager, make_property, make_unit

pytestmark = pytest.mark.django_db


def _portfolio(count):
    manager = make_manager(username=f"perf-{count}")
    target = make_property(name=f"Performance target {count}")
    target_unit = make_unit(target, identifier="1", square_feet=800)
    for index in range(count - 1):
        extra = make_property(name=f"Unrelated property {count}-{index}")
        make_unit(extra, identifier="1", square_feet=800)
    return manager, target, target_unit


@pytest.mark.parametrize("count", [1, 10, 25])
def test_unit_detail_query_count_is_independent_of_unrelated_properties(client, count):
    manager, _, unit = _portfolio(count)
    client.force_login(manager)

    with CaptureQueriesContext(connection) as captured:
        response = client.get(reverse("portfolio:unit-detail", args=[unit.pk]))

    assert response.status_code == 200
    assert len(captured) <= 35


@pytest.mark.parametrize("count", [1, 10, 25])
def test_property_detail_query_count_is_independent_of_unrelated_properties(client, count):
    manager, prop, _ = _portfolio(count)
    client.force_login(manager)

    with CaptureQueriesContext(connection) as captured:
        response = client.get(reverse("portfolio:property-detail", args=[prop.pk]))

    assert response.status_code == 200
    assert len(captured) <= 30


@pytest.mark.parametrize("count", [1, 10, 25])
def test_properties_list_query_count_does_not_add_a_query_per_card(client, count):
    manager, _, _ = _portfolio(count)
    client.force_login(manager)

    with CaptureQueriesContext(connection) as captured:
        response = client.get(reverse("portfolio:property-list"))

    assert response.status_code == 200
    assert len(captured) <= 45


@pytest.mark.parametrize("count", [1, 10, 25])
def test_recoveries_query_count_does_not_scale_with_every_property(client, count):
    manager, _, _ = _portfolio(count)
    client.force_login(manager)

    with CaptureQueriesContext(connection) as captured:
        response = client.get(reverse("responsibilities:overview"))

    assert response.status_code == 200
    assert len(captured) <= 30
