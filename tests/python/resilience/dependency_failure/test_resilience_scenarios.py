import pytest
import time
import requests
import grpc
from framework.python.infrastructure.k8s_client import KubernetesManager
from framework.python.grpc.client import OnlineBoutiqueGrpcClient
from framework.python.data.factories import TestDataFactory
from framework.python.utils.config import settings

@pytest.mark.resilience
@pytest.mark.destructive
class TestDistributedResilience:
    """Layer 4 controlled failure injection, graceful degradation, and recovery validation."""

    def test_adservice_outage_degrades_gracefully(self, k8s_manager: KubernetesManager):
        """RES-01: Non-critical adservice outage must NOT break home page product discovery."""
        if not k8s_manager.is_cluster_available():
            pytest.skip("Kubernetes cluster not available in current test environment")

        deployment = "adservice"
        try:
            # 1. Baseline check
            base_resp = requests.get(f"{settings.endpoints.frontend_http}/", timeout=5.0)
            assert base_resp.status_code == 200

            # 2. Inject fault: Scale adservice to 0 replicas
            print(f"[-] Scaling {deployment} to 0 replicas...")
            assert k8s_manager.scale_deployment(deployment, replicas=0)
            time.sleep(3)

            # 3. Drive test traffic: Home page must still return HTTP 200
            degraded_resp = requests.get(f"{settings.endpoints.frontend_http}/", timeout=5.0)
            assert degraded_resp.status_code == 200, "Home page failed when non-critical adservice was down"
            assert "Online Boutique" in degraded_resp.text
            print("[+] Verified: Home page rendered with HTTP 200 despite adservice outage.")

        finally:
            # 4. Remove fault & validate recovery
            print(f"[-] Restoring {deployment} to 1 replica...")
            k8s_manager.scale_deployment(deployment, replicas=1)
            k8s_manager.wait_for_rollout(deployment, timeout_sec=60)

    def test_payment_service_outage_fails_safely_without_false_order(
        self,
        k8s_manager: KubernetesManager,
        cart_client: OnlineBoutiqueGrpcClient,
        checkout_client: OnlineBoutiqueGrpcClient,
        clean_cart: str
    ):
        """RES-02: Payment service down must abort checkout with zero false order results."""
        if not k8s_manager.is_cluster_available():
            pytest.skip("Kubernetes cluster not available in current test environment")

        deployment = "paymentservice"
        user_id = clean_cart
        cart_client.add_cart_item(user_id=user_id, product_id="OLJCESPC7Z", quantity=1)

        try:
            # Inject fault: Scale paymentservice to 0 and wait until pods terminate
            print(f"[-] Scaling {deployment} to 0 replicas...")
            assert k8s_manager.scale_deployment(deployment, replicas=0)
            for _ in range(30):
                pods = k8s_manager.get_pods(label_selector=f"app={deployment}")
                if len(pods) == 0:
                    break
                time.sleep(1)

            # Drive traffic: Checkout PlaceOrder
            req = TestDataFactory.get_standard_place_order_request(user_id=user_id)
            with pytest.raises(grpc.RpcError) as exc_info:
                checkout_client.place_order(req)

            assert exc_info.value.code() in [grpc.StatusCode.UNAVAILABLE, grpc.StatusCode.INTERNAL]
            print("[+] Verified: Checkout aborted safely when paymentservice was unreachable.")

            # Cart should remain intact
            cart = cart_client.get_cart(user_id)
            assert len(cart.items) == 1

        finally:
            print(f"[-] Restoring {deployment} to 1 replica...")
            k8s_manager.scale_deployment(deployment, replicas=1)
            k8s_manager.wait_for_rollout(deployment, timeout_sec=60)

    def test_redis_pod_recovery_mttr(
        self,
        k8s_manager: KubernetesManager,
        cart_client: OnlineBoutiqueGrpcClient,
        clean_cart: str
    ):
        """RES-03: Deleting redis-cart pod evaluates CartService reconnection and measures recovery time."""
        if not k8s_manager.is_cluster_available():
            pytest.skip("Kubernetes cluster not available in current test environment")

        user_id = clean_cart
        cart_client.add_cart_item(user_id=user_id, product_id="OLJCESPC7Z", quantity=1)

        start_time = time.time()
        # Delete redis pod to trigger container recreation
        print("[-] Evicting redis-cart pod to measure recovery MTTR...")
        k8s_manager.delete_pods_by_label("app=redis-cart")

        # Poll cartservice until it recovers
        recovered = False
        attempts = 0
        while time.time() - start_time < 45.0:
            attempts += 1
            try:
                cart = cart_client.get_cart(user_id)
                recovered = True
                break
            except Exception:
                time.sleep(1)

        recovery_duration = time.time() - start_time
        print(f"[+] Recovery verified in {recovery_duration:.2f} seconds ({attempts} attempts).")
        assert recovered, "CartService failed to recover after Redis pod recreation"
        assert recovery_duration < 35.0, f"MTTR exceeded 35s limit: {recovery_duration:.2f}s"
