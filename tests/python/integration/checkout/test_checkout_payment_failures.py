import pytest
import grpc
from framework.python.grpc.client import OnlineBoutiqueGrpcClient
from framework.python.data.factories import TestDataFactory

@pytest.mark.integration
class TestCheckoutPaymentFailures:
    """Validates failure containment when PaymentService rejects transactions during checkout."""

    def test_checkout_aborts_on_expired_credit_card(
        self,
        cart_client: OnlineBoutiqueGrpcClient,
        checkout_client: OnlineBoutiqueGrpcClient,
        clean_cart: str
    ):
        user_id = clean_cart
        cart_client.add_cart_item(user_id=user_id, product_id="OLJCESPC7Z", quantity=1)

        req = TestDataFactory.get_standard_place_order_request(user_id=user_id)
        req.credit_card.CopyFrom(TestDataFactory.get_expired_card())

        with pytest.raises(grpc.RpcError) as exc_info:
            checkout_client.place_order(req)

        assert exc_info.value.code() == grpc.StatusCode.INTERNAL
        assert "failed to charge card" in exc_info.value.details().lower()

        # State integrity assertion: user's cart should NOT be emptied if payment failed
        cart = cart_client.get_cart(user_id=user_id)
        assert len(cart.items) == 1, "Cart was unexpectedly emptied after payment failure"

    def test_checkout_aborts_on_invalid_card_number(
        self,
        cart_client: OnlineBoutiqueGrpcClient,
        checkout_client: OnlineBoutiqueGrpcClient,
        clean_cart: str
    ):
        user_id = clean_cart
        cart_client.add_cart_item(user_id=user_id, product_id="66VCHSJNUP", quantity=1)

        req = TestDataFactory.get_standard_place_order_request(user_id=user_id)
        req.credit_card.CopyFrom(TestDataFactory.get_invalid_number_card())

        with pytest.raises(grpc.RpcError) as exc_info:
            checkout_client.place_order(req)

        assert exc_info.value.code() == grpc.StatusCode.INTERNAL
        cart = cart_client.get_cart(user_id=user_id)
        assert len(cart.items) == 1
