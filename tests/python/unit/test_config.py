import pytest
import os
from framework.python.utils.config import TestConfig

@pytest.mark.unit
class TestConfigLoading:
    """Validates configuration defaults, environment variable overrides, and endpoint parsing."""

    def test_default_config_values(self):
        cfg = TestConfig.load()
        assert cfg.default_timeout_sec == 5.0
        assert "http" in cfg.endpoints.frontend_http
        assert ":7070" in cfg.endpoints.cart_grpc
        assert ":5050" in cfg.endpoints.checkout_grpc

    def test_env_override(self, monkeypatch):
        monkeypatch.setenv("QE_TIMEOUT_SEC", "12.5")
        monkeypatch.setenv("QE_FRONTEND_HTTP", "http://custom-host:8080")
        
        cfg = TestConfig.load()
        assert cfg.default_timeout_sec == 12.5
        assert cfg.endpoints.frontend_http == "http://custom-host:8080"
