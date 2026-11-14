import pytest
from framework.python.grpc.client import OnlineBoutiqueGrpcClient
from framework.python.data.factories import TestDataFactory

@pytest.mark.integration
class TestCheckoutOrchestration:
    """Validates the distributed checkout orchestration pipeline spanning Cart, Catalog, Currency, Payment, Shipping, and Email."""

    def test_complete_distributed_checkout_flow(
        self,
        cart_client: OnlineBoutiqueGrpcClient,
        checkout_client: OnlineBoutiqueGrpcClient,
        catalog_client: OnlineBoutiqueGrpcClient,
        clean_cart: str
    ):
        user_id = clean_cart
        product_id = "OLJCESPC7Z"
        quantity = 2

        # 1. Fetch catalog item price for assertions
        catalog_product = catalog_client.get_product(product_id)

        # 2. Add to cart
        cart_client.add_cart_item(user_id=user_id, product_id=product_id, quantity=quantity)

        # 3. Place order via checkout service
        req = TestDataFactory.get_standard_place_order_request(user_id=user_id, email="sdet-tester@google.com")
        order_resp = checkout_client.place_order(req)
        order = order_resp.order

        # 4. Verify order properties
        assert order.order_id != ""
        assert order.shipping_tracking_id != ""
        assert order.shipping_address.street_address == req.address.street_address
        assert order.shipping_cost.currency_code == "USD"
        assert len(order.items) == 1
        assert order.items[0].item.product_id == product_id
        assert order.items[0].item.quantity == quantity
        assert order.items[0].cost.units == catalog_product.price_usd.units

        # 5. Verify cart cleanup after order
        post_cart = cart_client.get_cart(user_id=user_id)
        assert len(post_cart.items) == 0, "Cart was not emptied following successful checkout"
