import pytest
import sys
import os
sys.path.insert(0, os.path.abspath("framework/python/grpc"))
import demo_pb2
from framework.python.grpc.client import OnlineBoutiqueGrpcClient

@pytest.mark.service
class TestCurrencyService:
    """Direct Layer 1 validation of CurrencyService gRPC interface."""

    def test_get_supported_currencies_contains_standards(self, currency_client: OnlineBoutiqueGrpcClient):
        resp = currency_client.get_supported_currencies()
        codes = resp.currency_codes
        assert len(codes) >= 15
        assert "USD" in codes
        assert "EUR" in codes
        assert "JPY" in codes
        assert "GBP" in codes
        assert "CAD" in codes

    def test_convert_usd_to_eur(self, currency_client: OnlineBoutiqueGrpcClient):
        from_money = demo_pb2.Money(currency_code="USD", units=100, nanos=0)
        converted = currency_client.convert_currency(from_money=from_money, to_code="EUR")

        assert converted.currency_code == "EUR"
        assert converted.units > 0
        assert converted.nanos >= 0

    def test_convert_identity_returns_identical_amount(self, currency_client: OnlineBoutiqueGrpcClient):
        from_money = demo_pb2.Money(currency_code="USD", units=49, nanos=990000000)
        converted = currency_client.convert_currency(from_money=from_money, to_code="USD")

        assert converted.currency_code == "USD"
        assert converted.units == 49
        assert abs(converted.nanos - 990000000) < 10000000  # Within floating rounding tolerance

    def test_convert_unsupported_currency_returns_zero_fallback(self, currency_client: OnlineBoutiqueGrpcClient):
        """Observed upstream behavior: Unsupported target currency causes Math.floor(NaN) -> 0 units/nanos."""
        from_money = demo_pb2.Money(currency_code="USD", units=10, nanos=0)
        converted = currency_client.convert_currency(from_money=from_money, to_code="ZZZ_INVALID")
        assert converted.currency_code == "ZZZ_INVALID"
        assert converted.units == 0
        assert converted.nanos == 0
