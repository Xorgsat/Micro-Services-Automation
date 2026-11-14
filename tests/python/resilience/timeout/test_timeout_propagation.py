import pytest
import time
import grpc
from framework.python.grpc.client import OnlineBoutiqueGrpcClient
from framework.python.utils.config import settings

@pytest.mark.resilience
class TestTimeoutPropagation:
    """Evaluates timeout behavior, deadline propagation, and resource cleanup."""

    def test_client_side_timeout_aborts_slow_call(self):
        """A client with an ultra-short (100us) timeout should abort with DEADLINE_EXCEEDED."""
        client = OnlineBoutiqueGrpcClient(target=settings.endpoints.catalog_grpc, timeout=0.0001)
        
        start = time.time()
        with pytest.raises(grpc.RpcError) as exc_info:
            client.list_products()
        elapsed = time.time() - start

        assert exc_info.value.code() == grpc.StatusCode.DEADLINE_EXCEEDED
        assert elapsed < 1.0, f"Call did not abort promptly on deadline: elapsed {elapsed}s"
        client.close()

    def test_normal_call_completes_well_within_standard_timeout(self, catalog_client: OnlineBoutiqueGrpcClient):
        start = time.time()
        resp = catalog_client.list_products()
        elapsed = time.time() - start

        assert len(resp.products) > 0
        assert elapsed < 2.0, f"Healthy gRPC call took too long: {elapsed}s"
