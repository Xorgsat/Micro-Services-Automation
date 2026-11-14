import pytest
import time
import grpc
from framework.python.grpc.client import OnlineBoutiqueGrpcClient
from framework.python.data.factories import TestDataFactory

@pytest.mark.resilience
class TestRetryBehaviorEmpirical:
    """Empirically evaluates retry behavior across microservices boundaries."""

    def test_failed_charge_fails_fast_without_hidden_retries(self, payment_client: OnlineBoutiqueGrpcClient):
        """Validates that a permanent validation failure (unaccepted card) fails immediately with zero retries."""
        card = TestDataFactory.get_unsupported_amex_card()
        import demo_pb2
        amount = demo_pb2.Money(currency_code="USD", units=25, nanos=0)

        start = time.time()
        with pytest.raises(grpc.RpcError) as exc_info:
            payment_client.charge(amount=amount, card=card)
        elapsed = time.time() - start

        # A service without retries fails in < 500ms
        assert elapsed < 1.0, f"Call took {elapsed}s, suggesting unexpected retry backoff loops"
        assert exc_info.value.code() in [grpc.StatusCode.INVALID_ARGUMENT, grpc.StatusCode.INTERNAL, grpc.StatusCode.UNKNOWN]
