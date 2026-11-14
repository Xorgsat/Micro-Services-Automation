import pytest
import grpc
from framework.python.grpc.client import OnlineBoutiqueGrpcClient

@pytest.mark.service
class TestProductCatalogService:
    """Direct Layer 1 validation of ProductCatalogService gRPC interface."""

    def test_list_products_returns_known_catalog(self, catalog_client: OnlineBoutiqueGrpcClient):
        resp = catalog_client.list_products()
        assert len(resp.products) >= 9, "Expected at least 9 products in catalog"

        product_ids = [p.id for p in resp.products]
        assert "OLJCESPC7Z" in product_ids
        assert "66VCHSJNUP" in product_ids

    def test_get_product_by_valid_id(self, catalog_client: OnlineBoutiqueGrpcClient):
        product = catalog_client.get_product("OLJCESPC7Z")
        assert product.id == "OLJCESPC7Z"
        assert product.name == "Sunglasses"
        assert product.price_usd.currency_code == "USD"
        assert product.price_usd.units == 19
        assert product.price_usd.nanos == 990000000
        assert "accessories" in product.categories

    def test_get_product_by_invalid_id_raises_not_found(self, catalog_client: OnlineBoutiqueGrpcClient):
        with pytest.raises(grpc.RpcError) as exc_info:
            catalog_client.get_product("NON_EXISTENT_ID")
        assert exc_info.value.code() in [grpc.StatusCode.NOT_FOUND, grpc.StatusCode.INTERNAL]

    def test_search_products_matching_query(self, catalog_client: OnlineBoutiqueGrpcClient):
        resp = catalog_client.search_products(query="sunglasses")
        assert len(resp.results) >= 1
        assert any(p.id == "OLJCESPC7Z" for p in resp.results)

    def test_search_products_empty_results(self, catalog_client: OnlineBoutiqueGrpcClient):
        resp = catalog_client.search_products(query="xyz_non_existent_gadget_123")
        assert len(resp.results) == 0
