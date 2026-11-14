import pytest
import grpc
from framework.python.grpc.client import OnlineBoutiqueGrpcClient
from framework.python.data.factories import TestDataFactory

@pytest.mark.integration
class TestDownstreamCascades:
    """Validates how downstream service responses cascade across upstream orchestrators."""

    def test_checkout_handles_empty_cart_gracefully(
        self,
        checkout_client: OnlineBoutiqueGrpcClient,
        clean_cart: str
    ):
        """Validates checkout behavior when cart is empty (observed upstream design finding)."""
        user_id = clean_cart
        req = TestDataFactory.get_standard_place_order_request(user_id=user_id)

        # In Online Boutique, checkout service does not assert len(cartItems) > 0.
        # It successfully charges shipping cost and ships 0 items.
        resp = checkout_client.place_order(req)
        assert resp.order.order_id != ""
        assert len(resp.order.items) == 0, "Expected order to have 0 items when cart was empty"

    def test_currency_conversion_cascades_into_checkout_totals(
        self,
        cart_client: OnlineBoutiqueGrpcClient,
        checkout_client: OnlineBoutiqueGrpcClient,
        clean_cart: str
    ):
        """Checkout with non-USD currency should convert item and shipping prices."""
        user_id = clean_cart
        cart_client.add_cart_item(user_id=user_id, product_id="OLJCESPC7Z", quantity=1)

        req = TestDataFactory.get_standard_place_order_request(user_id=user_id)
        req.user_currency = "EUR"

        resp = checkout_client.place_order(req)
        assert resp.order.shipping_cost.currency_code == "EUR"
        assert resp.order.items[0].cost.currency_code == "EUR"
