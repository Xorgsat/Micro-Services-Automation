import pytest
from framework.python.diagnostics.collector import DiagnosticsCollector

@pytest.mark.unit
class TestDiagnosticsCollector:
    """Validates Failure Diagnostic Card generation, formatting, and redaction."""

    def test_failure_card_formatting(self, tmp_path):
        collector = DiagnosticsCollector(output_dir=str(tmp_path))
        card = collector.generate_failure_card(
            test_name="test_checkout_mock_failure",
            execution_id="qe-run-test123",
            workflow="Frontend -> Checkout -> Payment",
            observed="Connection refused",
            expected="Graceful failure handling",
            actual="Exception thrown",
            service_labels=["paymentservice"],
            trace_id="trace-abc-123",
        )

        assert "TEST FAILURE SUMMARY" in card
        assert "qe-run-test123" in card
        assert "Frontend -> Checkout -> Payment" in card
        assert "trace-abc-123" in card
        assert "Connection refused" in card
