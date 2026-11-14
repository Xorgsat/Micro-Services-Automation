import pytest
import sys
import os
sys.path.insert(0, os.path.abspath("framework/python/grpc"))
import demo_pb2
from framework.python.grpc.client import OnlineBoutiqueGrpcClient
from framework.python.data.factories import TestDataFactory

@pytest.mark.service
class TestShippingService:
    """Direct Layer 1 validation of ShippingService gRPC interface."""

    def test_get_quote_returns_positive_usd_cost(self, shipping_client: OnlineBoutiqueGrpcClient):
        address = TestDataFactory.get_standard_shipping_address()
        items = [TestDataFactory.get_sample_cart_item("OLJCESPC7Z", 2)]

        resp = shipping_client.get_shipping_quote(address=address, items=items)
        assert resp.cost_usd.currency_code == "USD"
        assert resp.cost_usd.units >= 0
        assert resp.cost_usd.nanos >= 0
        assert (resp.cost_usd.units > 0 or resp.cost_usd.nanos > 0)

    def test_ship_order_returns_deterministic_tracking_id(self, shipping_client: OnlineBoutiqueGrpcClient):
        address = TestDataFactory.get_standard_shipping_address()
        items = [TestDataFactory.get_sample_cart_item("OLJCESPC7Z", 1)]

        resp1 = shipping_client.ship_order(address=address, items=items)
        resp2 = shipping_client.ship_order(address=address, items=items)

        assert resp1.tracking_id != ""
        # Upstream uses address hash for tracking ID, so identical addresses yield identical tracking IDs
        assert resp1.tracking_id == resp2.tracking_id
