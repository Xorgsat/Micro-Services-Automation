import uuid
import random
from typing import List, Dict, Any
import sys
import os

# Ensure framework/python/grpc is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "grpc")))
import demo_pb2

class TestDataFactory:
    """Generates isolated, reproducible test data objects for Online Boutique tests."""

    @staticmethod
    def generate_user_id(prefix: str = "qe") -> str:
        """Generates a parallel-safe isolated user ID."""
        return f"{prefix}_{uuid.uuid4().hex[:12]}"

    @staticmethod
    def generate_execution_id() -> str:
        """Generates a unique test execution ID for correlation."""
        return f"qe-run-{uuid.uuid4().hex[:8]}"

    @staticmethod
    def get_valid_visa_card() -> demo_pb2.CreditCardInfo:
        return demo_pb2.CreditCardInfo(
            credit_card_number="4111111111111111",
            credit_card_cvv=123,
            credit_card_expiration_year=2030,
            credit_card_expiration_month=12,
        )

    @staticmethod
    def get_valid_mastercard() -> demo_pb2.CreditCardInfo:
        return demo_pb2.CreditCardInfo(
            credit_card_number="5100000000000000",
            credit_card_cvv=456,
            credit_card_expiration_year=2030,
            credit_card_expiration_month=11,
        )

    @staticmethod
    def get_unsupported_amex_card() -> demo_pb2.CreditCardInfo:
        """AMEX cards are rejected upstream by paymentservice."""
        return demo_pb2.CreditCardInfo(
            credit_card_number="340000000000000",
            credit_card_cvv=789,
            credit_card_expiration_year=2030,
            credit_card_expiration_month=5,
        )

    @staticmethod
    def get_expired_card() -> demo_pb2.CreditCardInfo:
        return demo_pb2.CreditCardInfo(
            credit_card_number="4111111111111111",
            credit_card_cvv=123,
            credit_card_expiration_year=2020,
            credit_card_expiration_month=1,
        )

    @staticmethod
    def get_invalid_number_card() -> demo_pb2.CreditCardInfo:
        return demo_pb2.CreditCardInfo(
            credit_card_number="9999999999999999",
            credit_card_cvv=123,
            credit_card_expiration_year=2030,
            credit_card_expiration_month=12,
        )

    @staticmethod
    def get_standard_shipping_address() -> demo_pb2.Address:
        return demo_pb2.Address(
            street_address="1600 Amphitheatre Pkwy",
            city="Mountain View",
            state="CA",
            country="USA",
            zip_code=94043,
        )

    @staticmethod
    def get_known_catalog_product_ids() -> List[str]:
        """Known verified products present in products.json."""
        return [
            "OLJCESPC7Z",  # Sunglasses
            "66VCHSJNUP",  # Tank Top
            "1YMWWN1N4O",  # Watch
            "L9ECAV7KIM",  # Terrarium
            "2ZYFJ3GM2N",  # Hairdryer
            "0PUK6TGMSL",  # Vintage Typewriter
        ]

    @staticmethod
    def get_sample_cart_item(product_id: str = "OLJCESPC7Z", quantity: int = 1) -> demo_pb2.CartItem:
        return demo_pb2.CartItem(
            product_id=product_id,
            quantity=quantity,
        )

    @staticmethod
    def get_standard_place_order_request(user_id: str, email: str = "buyer@example.com") -> demo_pb2.PlaceOrderRequest:
        return demo_pb2.PlaceOrderRequest(
            user_id=user_id,
            user_currency="USD",
            address=TestDataFactory.get_standard_shipping_address(),
            email=email,
            credit_card=TestDataFactory.get_valid_visa_card(),
        )
