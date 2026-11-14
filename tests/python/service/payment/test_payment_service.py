import pytest
import grpc
import sys
import os
sys.path.insert(0, os.path.abspath("framework/python/grpc"))
import demo_pb2
from framework.python.grpc.client import OnlineBoutiqueGrpcClient
from framework.python.data.factories import TestDataFactory

@pytest.mark.service
class TestPaymentService:
    """Direct Layer 1 validation of PaymentService gRPC interface."""

    def test_charge_with_valid_visa_succeeds(self, payment_client: OnlineBoutiqueGrpcClient):
        amount = demo_pb2.Money(currency_code="USD", units=50, nanos=0)
        card = TestDataFactory.get_valid_visa_card()

        resp = payment_client.charge(amount=amount, card=card)
        assert resp.transaction_id != ""
        assert len(resp.transaction_id) == 36  # UUID v4 format

    def test_charge_with_valid_mastercard_succeeds(self, payment_client: OnlineBoutiqueGrpcClient):
        amount = demo_pb2.Money(currency_code="USD", units=125, nanos=500000000)
        card = TestDataFactory.get_valid_mastercard()

        resp = payment_client.charge(amount=amount, card=card)
        assert resp.transaction_id != ""
        assert len(resp.transaction_id) == 36

    def test_charge_with_unaccepted_amex_fails(self, payment_client: OnlineBoutiqueGrpcClient):
        """Paymentservice rejects AMEX cards with UnacceptedCreditCard error."""
        amount = demo_pb2.Money(currency_code="USD", units=20, nanos=0)
        card = TestDataFactory.get_unsupported_amex_card()

        with pytest.raises(grpc.RpcError) as exc_info:
            payment_client.charge(amount=amount, card=card)
        # Node.js paymentservice throws Error with this.code=400, mapped by gRPC to UNKNOWN
        assert exc_info.value.code() in [grpc.StatusCode.UNKNOWN, grpc.StatusCode.INVALID_ARGUMENT, grpc.StatusCode.INTERNAL]

    def test_charge_with_expired_card_fails(self, payment_client: OnlineBoutiqueGrpcClient):
        """Paymentservice rejects cards with expiration dates in the past."""
        amount = demo_pb2.Money(currency_code="USD", units=30, nanos=0)
        card = TestDataFactory.get_expired_card()

        with pytest.raises(grpc.RpcError) as exc_info:
            payment_client.charge(amount=amount, card=card)
        assert exc_info.value.code() in [grpc.StatusCode.UNKNOWN, grpc.StatusCode.INVALID_ARGUMENT, grpc.StatusCode.INTERNAL]

    def test_charge_with_invalid_card_number_fails(self, payment_client: OnlineBoutiqueGrpcClient):
        amount = demo_pb2.Money(currency_code="USD", units=30, nanos=0)
        card = TestDataFactory.get_invalid_number_card()

        with pytest.raises(grpc.RpcError) as exc_info:
            payment_client.charge(amount=amount, card=card)
        assert exc_info.value.code() in [grpc.StatusCode.UNKNOWN, grpc.StatusCode.INVALID_ARGUMENT, grpc.StatusCode.INTERNAL]
