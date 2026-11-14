import subprocess
import time
import json
from typing import Dict, Any, List, Optional

class KubernetesManager:
    """Manages Kubernetes workloads and fault orchestration via kubectl and Python client."""

    def __init__(self, namespace: str = "default"):
        self.namespace = namespace

    def is_cluster_available(self) -> bool:
        res = subprocess.run(
            ["kubectl", "cluster-info"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        return res.returncode == 0

    def get_pods(self, label_selector: Optional[str] = None) -> List[Dict[str, Any]]:
        cmd = ["kubectl", "get", "pods", "-n", self.namespace, "-o", "json"]
        if label_selector:
            cmd.extend(["-l", label_selector])
        
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if res.returncode != 0:
            return []
        
        data = json.loads(res.stdout)
        return data.get("items", [])

    def get_deployment_replicas(self, deployment_name: str) -> Dict[str, int]:
        cmd = [
            "kubectl", "get", "deployment", deployment_name,
            "-n", self.namespace, "-o", "json"
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if res.returncode != 0:
            return {"ready": 0, "available": 0, "spec": 0}
        
        data = json.loads(res.stdout)
        status = data.get("status", {})
        spec = data.get("spec", {})
        return {
            "spec": spec.get("replicas", 0),
            "ready": status.get("readyReplicas", 0),
            "available": status.get("availableReplicas", 0),
        }

    def scale_deployment(self, deployment_name: str, replicas: int) -> bool:
        cmd = [
            "kubectl", "scale", f"deployment/{deployment_name}",
            f"--replicas={replicas}", "-n", self.namespace
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return res.returncode == 0

    def delete_pods_by_label(self, label_selector: str) -> bool:
        cmd = [
            "kubectl", "delete", "pods", "-l", label_selector,
            "-n", self.namespace, "--grace-period=0", "--force"
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return res.returncode == 0

    def wait_for_rollout(self, deployment_name: str, timeout_sec: int = 60) -> bool:
        cmd = [
            "kubectl", "rollout", "status", f"deployment/{deployment_name}",
            "-n", self.namespace, f"--timeout={timeout_sec}s"
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return res.returncode == 0

    def get_pod_logs(self, label_selector: str, tail: int = 50) -> str:
        cmd = [
            "kubectl", "logs", "-l", label_selector,
            "-n", self.namespace, f"--tail={tail}"
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return res.stdout if res.returncode == 0 else ""

    def get_recent_events(self, limit: int = 15) -> str:
        cmd = [
            "kubectl", "get", "events", "-n", self.namespace,
            "--sort-by=.lastTimestamp"
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if res.returncode == 0:
            lines = res.stdout.strip().split("\n")
            return "\n".join(lines[-limit:])
        return ""
