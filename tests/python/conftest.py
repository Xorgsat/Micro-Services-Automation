import pytest
import os
import sys
import uuid

# Ensure root directory and framework/python are in sys.path
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT_DIR)
sys.path.insert(0, os.path.join(ROOT_DIR, "framework", "python"))
sys.path.insert(0, os.path.join(ROOT_DIR, "framework", "python", "grpc"))

from framework.python.utils.config import settings
from framework.python.grpc.client import OnlineBoutiqueGrpcClient
from framework.python.api.frontend_client import FrontendHttpClient
from framework.python.infrastructure.k8s_client import KubernetesManager
from framework.python.data.factories import TestDataFactory
from framework.python.diagnostics.collector import DiagnosticsCollector

@pytest.fixture(scope="session")
def execution_id() -> str:
    """Session-level execution ID."""
    return TestDataFactory.generate_execution_id()

@pytest.fixture(scope="function")
def isolated_user_id() -> str:
    """Unique parallel-safe user ID for cart and checkout operations."""
    return TestDataFactory.generate_user_id()

@pytest.fixture(scope="session")
def k8s_manager() -> KubernetesManager:
    return KubernetesManager(namespace=settings.namespace)

@pytest.fixture(scope="session")
def diagnostics_collector() -> DiagnosticsCollector:
    return DiagnosticsCollector()

@pytest.fixture(scope="session")
def frontend_client() -> FrontendHttpClient:
    return FrontendHttpClient(base_url=settings.endpoints.frontend_http)

@pytest.fixture(scope="function")
def cart_client(execution_id: str) -> OnlineBoutiqueGrpcClient:
    client = OnlineBoutiqueGrpcClient(target=settings.endpoints.cart_grpc, execution_id=execution_id)
    yield client
    client.close()

@pytest.fixture(scope="function")
def catalog_client(execution_id: str) -> OnlineBoutiqueGrpcClient:
    client = OnlineBoutiqueGrpcClient(target=settings.endpoints.catalog_grpc, execution_id=execution_id)
    yield client
    client.close()

@pytest.fixture(scope="function")
def currency_client(execution_id: str) -> OnlineBoutiqueGrpcClient:
    client = OnlineBoutiqueGrpcClient(target=settings.endpoints.currency_grpc, execution_id=execution_id)
    yield client
    client.close()

@pytest.fixture(scope="function")
def payment_client(execution_id: str) -> OnlineBoutiqueGrpcClient:
    client = OnlineBoutiqueGrpcClient(target=settings.endpoints.payment_grpc, execution_id=execution_id)
    yield client
    client.close()

@pytest.fixture(scope="function")
def shipping_client(execution_id: str) -> OnlineBoutiqueGrpcClient:
    client = OnlineBoutiqueGrpcClient(target=settings.endpoints.shipping_grpc, execution_id=execution_id)
    yield client
    client.close()

@pytest.fixture(scope="function")
def email_client(execution_id: str) -> OnlineBoutiqueGrpcClient:
    client = OnlineBoutiqueGrpcClient(target=settings.endpoints.email_grpc, execution_id=execution_id)
    yield client
    client.close()

@pytest.fixture(scope="function")
def checkout_client(execution_id: str) -> OnlineBoutiqueGrpcClient:
    client = OnlineBoutiqueGrpcClient(target=settings.endpoints.checkout_grpc, execution_id=execution_id)
    yield client
    client.close()

@pytest.fixture(scope="function")
def ad_client(execution_id: str) -> OnlineBoutiqueGrpcClient:
    client = OnlineBoutiqueGrpcClient(target=settings.endpoints.ad_grpc, execution_id=execution_id)
    yield client
    client.close()

@pytest.fixture(scope="function")
def clean_cart(cart_client: OnlineBoutiqueGrpcClient, isolated_user_id: str):
    """Guarantees cart is emptied before and after test."""
    try:
        cart_client.empty_cart(isolated_user_id)
    except Exception:
        pass
    yield isolated_user_id
    try:
        cart_client.empty_cart(isolated_user_id)
    except Exception:
        pass

@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Hook to capture distributed diagnostics on test failures."""
    outcome = yield
    report = outcome.get_result()

    if report.when == "call" and report.failed:
        collector = DiagnosticsCollector()
        exec_id = getattr(item, "_execution_id", "qe-auto-run")
        test_name = item.nodeid
        
        # Check if test specifies service labels
        service_marker = item.get_closest_marker("services")
        services = service_marker.args if service_marker else ["frontend", "checkoutservice", "paymentservice", "cartservice"]

        card = collector.generate_failure_card(
            test_name=test_name,
            execution_id=exec_id,
            workflow=f"Observed during execution of {item.name}",
            observed=str(report.longreprtext)[:300],
            expected="Test assertions to succeed",
            actual="AssertionError or Exception raised",
            service_labels=list(services),
        )
        print(card)
