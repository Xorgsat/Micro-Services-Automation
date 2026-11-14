import pytest
from framework.python.api.frontend_client import FrontendHttpClient
from framework.python.grpc.client import OnlineBoutiqueGrpcClient
from framework.python.utils.config import settings

@pytest.mark.integration
class TestFrontendIntegration:
    """Layer 3 integration testing between HTTP edge frontend and backend gRPC services."""

    def test_home_page_renders_catalog_and_sets_session(self, frontend_client: FrontendHttpClient):
        resp = frontend_client.get_home()
        assert resp.status_code == 200
        assert "Online Boutique" in resp.text
        # Assert session cookie was set
        assert frontend_client.session_id is not None
        assert len(frontend_client.session_id) > 10

    def test_product_detail_page_renders(self, frontend_client: FrontendHttpClient):
        product_id = "OLJCESPC7Z"
        resp = frontend_client.get_product(product_id)
        assert resp.status_code == 200
        assert "Sunglasses" in resp.text
        assert "$19.99" in resp.text or "19.99" in resp.text

    def test_http_add_to_cart_and_verify_via_grpc(
        self,
        cart_client: OnlineBoutiqueGrpcClient
    ):
        """Cross-layer test: Add item via HTTP, then verify backend gRPC CartService directly!"""
        client = FrontendHttpClient(base_url=settings.endpoints.frontend_http)
        product_id = "66VCHSJNUP"
        quantity = 3

        # 1. Trigger HTTP post
        add_resp = client.add_to_cart(product_id=product_id, quantity=quantity)
        assert add_resp.status_code in [200, 302]

        user_id = client.session_id
        assert user_id is not None

        # 2. Query CartService gRPC with the HTTP session ID
        cart = cart_client.get_cart(user_id=user_id)
        assert len(cart.items) >= 1
        found = False
        for it in cart.items:
            if it.product_id == product_id and it.quantity == quantity:
                found = True
        assert found, f"Item {product_id} with quantity {quantity} not found in gRPC cart for session {user_id}"

        # 3. Clean up
        cart_client.empty_cart(user_id=user_id)

    def test_change_currency_reflects_in_subsequent_pages(self, frontend_client: FrontendHttpClient):
        # Change to EUR
        curr_resp = frontend_client.set_currency("EUR")
        assert curr_resp.status_code in [200, 302]

        # Verify home page renders EUR
        home_resp = frontend_client.get_home()
        assert home_resp.status_code == 200
        assert "EUR" in home_resp.text or "€" in home_resp.text
