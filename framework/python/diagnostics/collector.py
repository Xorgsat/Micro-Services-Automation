import os
import datetime
from typing import Optional, List, Dict, Any
from framework.python.infrastructure.k8s_client import KubernetesManager

class DiagnosticsCollector:
    """Harvests distributed telemetry and generates standardized diagnostic cards on test failures."""

    def __init__(self, output_dir: str = "reports/diagnostics"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self.k8s = KubernetesManager()

    def generate_failure_card(
        self,
        test_name: str,
        execution_id: str,
        workflow: str,
        observed: str,
        expected: str,
        actual: str,
        service_labels: List[str],
        trace_id: Optional[str] = None,
    ) -> str:
        timestamp = datetime.datetime.utcnow().isoformat() + "Z"
        trace_display = trace_id if trace_id else "NOT AVAILABLE (Tracing uninstrumented or disabled in upstream service)"

        # Collect infrastructure pod status
        infra_status_lines = []
        app_logs_lines = []

        if self.k8s.is_cluster_available():
            for label in service_labels:
                pods = self.k8s.get_pods(label_selector=f"app={label}")
                if pods:
                    for p in pods:
                        pname = p.get("metadata", {}).get("name", "unknown")
                        phase = p.get("status", {}).get("phase", "unknown")
                        restarts = 0
                        ready = False
                        cs = p.get("status", {}).get("containerStatuses", [])
                        if cs:
                            restarts = cs[0].get("restartCount", 0)
                            ready = cs[0].get("ready", False)
                        infra_status_lines.append(f"  - {pname}: {phase} (Ready: {ready}, Restarts: {restarts})")
                else:
                    infra_status_lines.append(f"  - app={label}: No pods found")

                logs = self.k8s.get_pod_logs(label_selector=f"app={label}", tail=10)
                if logs.strip():
                    app_logs_lines.append(f"--- [Logs for app={label}] ---\n{logs.strip()}")
            
            recent_events = self.k8s.get_recent_events(limit=8)
        else:
            infra_status_lines.append("  - Kubernetes cluster unavailable or direct testing mode")
            recent_events = "N/A"

        infra_block = "\n".join(infra_status_lines) if infra_status_lines else "  - None"
        logs_block = "\n".join(app_logs_lines) if app_logs_lines else "  - No logs captured"

        card = f"""
================================================================================
                         TEST FAILURE SUMMARY                                   
================================================================================
Test:           {test_name}
Execution ID:   {execution_id}
Timestamp:      {timestamp}
Workflow:       {workflow}

Observed:
{observed}

Expected:
{expected}

Actual:
{actual}

Infrastructure State:
{infra_block}

Trace ID:
{trace_display}

Evidence:
- Pytest Assertion / Status
- Application Logs:
{logs_block}

- Recent Kubernetes Events:
{recent_events}
================================================================================
"""
        # Save to disk
        filename = f"{execution_id}_{test_name.replace('/', '_').replace(':', '_')}.txt"
        filepath = os.path.join(self.output_dir, filename)
        try:
            with open(filepath, "w") as f:
                f.write(card)
        except Exception:
            pass

        return card
