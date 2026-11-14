import pytest
import grpc
from framework.python.grpc.client import OnlineBoutiqueGrpcClient
from framework.python.data.factories import TestDataFactory

@pytest.mark.service
class TestCheckoutServiceDirect:
    """Direct Layer 1 validation of CheckoutService gRPC interface."""

    def test_place_order_with_prepopulated_cart(
        self,
        cart_client: OnlineBoutiqueGrpcClient,
        checkout_client: OnlineBoutiqueGrpcClient,
        clean_cart: str
    ):
        """Full direct RPC execution of PlaceOrder."""
        user_id = clean_cart
        product_id = "OLJCESPC7Z"
        quantity = 1

        # Precondition: add item to cart
        cart_client.add_cart_item(user_id=user_id, product_id=product_id, quantity=quantity)

        # Place Order
        req = TestDataFactory.get_standard_place_order_request(user_id=user_id)
        resp = checkout_client.place_order(req)

        assert resp.order.order_id != ""
        assert resp.order.shipping_tracking_id != ""
        assert len(resp.order.items) == 1
        assert resp.order.items[0].item.product_id == product_id
        assert resp.order.items[0].item.quantity == quantity

        # Postcondition: Cart must be empty after successful checkout
        cart = cart_client.get_cart(user_id)
        assert len(cart.items) == 0

    def test_place_order_with_unaccepted_card_fails(
        self,
        cart_client: OnlineBoutiqueGrpcClient,
        checkout_client: OnlineBoutiqueGrpcClient,
        clean_cart: str
    ):
        """Checkout must fail safely when payment card is rejected."""
        user_id = clean_cart
        cart_client.add_cart_item(user_id=user_id, product_id="OLJCESPC7Z", quantity=1)

        req = TestDataFactory.get_standard_place_order_request(user_id=user_id)
        req.credit_card.CopyFrom(TestDataFactory.get_unsupported_amex_card())

        with pytest.raises(grpc.RpcError) as exc_info:
            checkout_client.place_order(req)

        assert exc_info.value.code() == grpc.StatusCode.INTERNAL
        assert "failed to charge card" in exc_info.value.details().lower()

        # Cart should NOT be emptied if payment failed
        cart = cart_client.get_cart(user_id)
        assert len(cart.items) == 1
