import grpc
import sys
import os
from typing import Optional, List, Tuple, Any

# Ensure framework/python/grpc is in sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
import demo_pb2
import demo_pb2_grpc
from grpc.health.v1 import health_pb2, health_pb2_grpc

class MetadataClientInterceptor(
    grpc.UnaryUnaryClientInterceptor,
    grpc.UnaryStreamClientInterceptor,
    grpc.StreamUnaryClientInterceptor,
    grpc.StreamStreamClientInterceptor
):
    """Injects test execution and correlation headers into outgoing gRPC calls."""
    def __init__(self, execution_id: str):
        self.execution_id = execution_id

    def _intercept_call(self, continuation, client_call_details, request_or_iterator):
        metadata = []
        if client_call_details.metadata:
            metadata = list(client_call_details.metadata)
        metadata.append(("x-test-execution-id", self.execution_id))
        new_details = client_call_details._replace(metadata=metadata)
        return continuation(new_details, request_or_iterator)

    def intercept_unary_unary(self, continuation, client_call_details, request):
        return self._intercept_call(continuation, client_call_details, request)

    def intercept_unary_stream(self, continuation, client_call_details, request):
        return self._intercept_call(continuation, client_call_details, request)

    def intercept_stream_unary(self, continuation, client_call_details, request_iterator):
        return self._intercept_call(continuation, client_call_details, request_iterator)

    def intercept_stream_stream(self, continuation, client_call_details, request_iterator):
        return self._intercept_call(continuation, client_call_details, request_iterator)


class OnlineBoutiqueGrpcClient:
    """Consolidated typed gRPC client for Online Boutique services."""

    def __init__(self, target: str, execution_id: Optional[str] = None, timeout: float = 5.0):
        self.target = target
        self.timeout = timeout
        self.execution_id = execution_id or "qe-default-run"
        
        raw_channel = grpc.insecure_channel(target)
        interceptor = MetadataClientInterceptor(self.execution_id)
        self.channel = grpc.intercept_channel(raw_channel, interceptor)

        # Stubs
        self.cart_stub = demo_pb2_grpc.CartServiceStub(self.channel)
        self.catalog_stub = demo_pb2_grpc.ProductCatalogServiceStub(self.channel)
        self.currency_stub = demo_pb2_grpc.CurrencyServiceStub(self.channel)
        self.payment_stub = demo_pb2_grpc.PaymentServiceStub(self.channel)
        self.shipping_stub = demo_pb2_grpc.ShippingServiceStub(self.channel)
        self.email_stub = demo_pb2_grpc.EmailServiceStub(self.channel)
        self.checkout_stub = demo_pb2_grpc.CheckoutServiceStub(self.channel)
        self.ad_stub = demo_pb2_grpc.AdServiceStub(self.channel)
        self.recs_stub = demo_pb2_grpc.RecommendationServiceStub(self.channel)
        self.health_stub = health_pb2_grpc.HealthStub(self.channel)

    def check_health(self, service_name: str = "") -> health_pb2.HealthCheckResponse:
        req = health_pb2.HealthCheckRequest(service=service_name)
        return self.health_stub.Check(req, timeout=self.timeout)

    # CartService wrappers
    def add_cart_item(self, user_id: str, product_id: str, quantity: int) -> demo_pb2.Empty:
        req = demo_pb2.AddItemRequest(
            user_id=user_id,
            item=demo_pb2.CartItem(product_id=product_id, quantity=quantity)
        )
        return self.cart_stub.AddItem(req, timeout=self.timeout)

    def get_cart(self, user_id: str) -> demo_pb2.Cart:
        req = demo_pb2.GetCartRequest(user_id=user_id)
        return self.cart_stub.GetCart(req, timeout=self.timeout)

    def empty_cart(self, user_id: str) -> demo_pb2.Empty:
        req = demo_pb2.EmptyCartRequest(user_id=user_id)
        return self.cart_stub.EmptyCart(req, timeout=self.timeout)

    # ProductCatalogService wrappers
    def list_products(self) -> demo_pb2.ListProductsResponse:
        return self.catalog_stub.ListProducts(demo_pb2.Empty(), timeout=self.timeout)

    def get_product(self, product_id: str) -> demo_pb2.Product:
        return self.catalog_stub.GetProduct(demo_pb2.GetProductRequest(id=product_id), timeout=self.timeout)

    def search_products(self, query: str) -> demo_pb2.SearchProductsResponse:
        return self.catalog_stub.SearchProducts(demo_pb2.SearchProductsRequest(query=query), timeout=self.timeout)

    # CurrencyService wrappers
    def get_supported_currencies(self) -> demo_pb2.GetSupportedCurrenciesResponse:
        return self.currency_stub.GetSupportedCurrencies(demo_pb2.Empty(), timeout=self.timeout)

    def convert_currency(self, from_money: demo_pb2.Money, to_code: str) -> demo_pb2.Money:
        req = demo_pb2.CurrencyConversionRequest(to_code=to_code)
        getattr(req, "from").CopyFrom(from_money)
        return self.currency_stub.Convert(req, timeout=self.timeout)

    # PaymentService wrappers
    def charge(self, amount: demo_pb2.Money, card: demo_pb2.CreditCardInfo) -> demo_pb2.ChargeResponse:
        req = demo_pb2.ChargeRequest(amount=amount, credit_card=card)
        return self.payment_stub.Charge(req, timeout=self.timeout)

    # ShippingService wrappers
    def get_shipping_quote(self, address: demo_pb2.Address, items: List[demo_pb2.CartItem]) -> demo_pb2.GetQuoteResponse:
        req = demo_pb2.GetQuoteRequest(address=address, items=items)
        return self.shipping_stub.GetQuote(req, timeout=self.timeout)

    def ship_order(self, address: demo_pb2.Address, items: List[demo_pb2.CartItem]) -> demo_pb2.ShipOrderResponse:
        req = demo_pb2.ShipOrderRequest(address=address, items=items)
        return self.shipping_stub.ShipOrder(req, timeout=self.timeout)

    # EmailService wrappers
    def send_order_confirmation(self, email: str, order: demo_pb2.OrderResult) -> demo_pb2.Empty:
        req = demo_pb2.SendOrderConfirmationRequest(email=email, order=order)
        return self.email_stub.SendOrderConfirmation(req, timeout=self.timeout)

    # CheckoutService wrappers
    def place_order(self, request: demo_pb2.PlaceOrderRequest) -> demo_pb2.PlaceOrderResponse:
        return self.checkout_stub.PlaceOrder(request, timeout=self.timeout)

    # AdService wrappers
    def get_ads(self, context_keys: List[str]) -> demo_pb2.AdResponse:
        req = demo_pb2.AdRequest(context_keys=context_keys)
        return self.ad_stub.GetAds(req, timeout=self.timeout)

    def close(self):
        self.channel.close()
