import pytest
from framework.python.grpc.client import OnlineBoutiqueGrpcClient
from framework.python.data.factories import TestDataFactory

@pytest.mark.integration
class TestCartRedisIntegration:
    """Validates CartService persistence to Redis across independent client sessions."""

    def test_cart_persists_across_distinct_client_instances(self, clean_cart: str):
        user_id = clean_cart
        product_id = "OLJCESPC7Z"
        quantity = 4

        # Client A writes to cart
        from framework.python.utils.config import settings
        client_a = OnlineBoutiqueGrpcClient(target=settings.endpoints.cart_grpc, execution_id="writer-client")
        client_a.add_cart_item(user_id=user_id, product_id=product_id, quantity=quantity)
        client_a.close()

        # Client B (new connection) reads from cart
        client_b = OnlineBoutiqueGrpcClient(target=settings.endpoints.cart_grpc, execution_id="reader-client")
        cart = client_b.get_cart(user_id=user_id)
        client_b.close()

        assert len(cart.items) == 1
        assert cart.items[0].product_id == product_id
        assert cart.items[0].quantity == quantity

    def test_cart_data_isolation_between_distinct_users(self):
        """Validates that User 1's cart mutations never leak into User 2's cart in Redis."""
        user_1 = TestDataFactory.generate_user_id("user1")
        user_2 = TestDataFactory.generate_user_id("user2")

        from framework.python.utils.config import settings
        client = OnlineBoutiqueGrpcClient(target=settings.endpoints.cart_grpc)
        try:
            client.add_cart_item(user_id=user_1, product_id="OLJCESPC7Z", quantity=2)
            client.add_cart_item(user_id=user_2, product_id="66VCHSJNUP", quantity=5)

            cart_1 = client.get_cart(user_id=user_1)
            cart_2 = client.get_cart(user_id=user_2)

            assert len(cart_1.items) == 1
            assert cart_1.items[0].product_id == "OLJCESPC7Z"

            assert len(cart_2.items) == 1
            assert cart_2.items[0].product_id == "66VCHSJNUP"
        finally:
            client.empty_cart(user_id=user_1)
            client.empty_cart(user_id=user_2)
            client.close()
