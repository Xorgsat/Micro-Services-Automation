import os
from pydantic import BaseModel, Field

class ServiceEndpoints(BaseModel):
    frontend_http: str = Field(default="http://127.0.0.1:8080")
    cart_grpc: str = Field(default="127.0.0.1:7070")
    checkout_grpc: str = Field(default="127.0.0.1:5050")
    catalog_grpc: str = Field(default="127.0.0.1:3550")
    currency_grpc: str = Field(default="127.0.0.1:7000")
    payment_grpc: str = Field(default="127.0.0.1:50051")
    shipping_grpc: str = Field(default="127.0.0.1:50052")
    email_grpc: str = Field(default="127.0.0.1:5000")
    ad_grpc: str = Field(default="127.0.0.1:9555")

class TestConfig(BaseModel):
    __test__ = False
    env: str = Field(default="local")
    namespace: str = Field(default="default")
    default_timeout_sec: float = Field(default=5.0)
    connect_timeout_sec: float = Field(default=3.0)
    endpoints: ServiceEndpoints = Field(default_factory=ServiceEndpoints)
    
    @classmethod
    def load(cls) -> "TestConfig":
        return cls(
            env=os.getenv("QE_ENV", "local"),
            namespace=os.getenv("QE_K8S_NAMESPACE", "default"),
            default_timeout_sec=float(os.getenv("QE_TIMEOUT_SEC", "5.0")),
            endpoints=ServiceEndpoints(
                frontend_http=os.getenv("QE_FRONTEND_HTTP", "http://127.0.0.1:8080"),
                cart_grpc=os.getenv("QE_CART_GRPC", "127.0.0.1:7070"),
                checkout_grpc=os.getenv("QE_CHECKOUT_GRPC", "127.0.0.1:5050"),
                catalog_grpc=os.getenv("QE_CATALOG_GRPC", "127.0.0.1:3550"),
                currency_grpc=os.getenv("QE_CURRENCY_GRPC", "127.0.0.1:7000"),
                payment_grpc=os.getenv("QE_PAYMENT_GRPC", "127.0.0.1:50051"),
                shipping_grpc=os.getenv("QE_SHIPPING_GRPC", "127.0.0.1:50052"),
                email_grpc=os.getenv("QE_EMAIL_GRPC", "127.0.0.1:5000"),
                ad_grpc=os.getenv("QE_AD_GRPC", "127.0.0.1:9555"),
            )
        )

# Global singleton
settings = TestConfig.load()
