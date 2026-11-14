import pytest
import grpc
from framework.python.grpc.client import OnlineBoutiqueGrpcClient
from framework.python.data.factories import TestDataFactory

@pytest.mark.service
class TestCartService:
    """Direct Layer 1 validation of CartService gRPC interface."""

    def test_get_cart_for_new_user_returns_empty_cart(self, cart_client: OnlineBoutiqueGrpcClient, isolated_user_id: str):
        """New users should receive an empty cart without error."""
        cart = cart_client.get_cart(isolated_user_id)
        assert cart.user_id == isolated_user_id or cart.user_id == ""
        assert len(cart.items) == 0

    def test_add_item_and_retrieve_cart(self, cart_client: OnlineBoutiqueGrpcClient, clean_cart: str):
        """Adding an item should persist it and be retrievable."""
        user_id = clean_cart
        product_id = "OLJCESPC7Z"
        quantity = 2

        cart_client.add_cart_item(user_id=user_id, product_id=product_id, quantity=quantity)

        cart = cart_client.get_cart(user_id)
        assert len(cart.items) == 1
        assert cart.items[0].product_id == product_id
        assert cart.items[0].quantity == quantity

    def test_add_multiple_different_products(self, cart_client: OnlineBoutiqueGrpcClient, clean_cart: str):
        """Multiple distinct products should coexist in the cart."""
        user_id = clean_cart
        cart_client.add_cart_item(user_id=user_id, product_id="OLJCESPC7Z", quantity=1)
        cart_client.add_cart_item(user_id=user_id, product_id="66VCHSJNUP", quantity=3)

        cart = cart_client.get_cart(user_id)
        assert len(cart.items) == 2
        items_dict = {item.product_id: item.quantity for item in cart.items}
        assert items_dict["OLJCESPC7Z"] == 1
        assert items_dict["66VCHSJNUP"] == 3

    def test_add_same_product_accumulates_quantity(self, cart_client: OnlineBoutiqueGrpcClient, clean_cart: str):
        """Repeatedly adding the same product should increment its quantity."""
        user_id = clean_cart
        product_id = "1YMWWN1N4O"

        cart_client.add_cart_item(user_id=user_id, product_id=product_id, quantity=2)
        cart_client.add_cart_item(user_id=user_id, product_id=product_id, quantity=3)

        cart = cart_client.get_cart(user_id)
        assert len(cart.items) == 1
        assert cart.items[0].product_id == product_id
        assert cart.items[0].quantity == 5

    def test_empty_cart_clears_all_items(self, cart_client: OnlineBoutiqueGrpcClient, clean_cart: str):
        """EmptyCart should reset user's cart to zero items."""
        user_id = clean_cart
        cart_client.add_cart_item(user_id=user_id, product_id="OLJCESPC7Z", quantity=5)
        cart = cart_client.get_cart(user_id)
        assert len(cart.items) == 1

        cart_client.empty_cart(user_id)

        cleared_cart = cart_client.get_cart(user_id)
        assert len(cleared_cart.items) == 0
