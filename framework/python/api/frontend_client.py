import requests
from typing import Optional, Dict, Any, List

class FrontendHttpClient:
    """HTTP Client interacting directly with the Frontend web service."""

    def __init__(self, base_url: str = "http://127.0.0.1:8080", session_id: Optional[str] = None):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        if session_id:
            self.session.cookies.set("shop_session-id", session_id)

    @property
    def session_id(self) -> Optional[str]:
        return self.session.cookies.get("shop_session-id")

    def get_health(self) -> requests.Response:
        return self.session.get(f"{self.base_url}/_healthz", timeout=5.0)

    def get_home(self) -> requests.Response:
        return self.session.get(f"{self.base_url}/", timeout=5.0)

    def get_product(self, product_id: str) -> requests.Response:
        return self.session.get(f"{self.base_url}/product/{product_id}", timeout=5.0)

    def add_to_cart(self, product_id: str, quantity: int = 1) -> requests.Response:
        data = {
            "product_id": product_id,
            "quantity": str(quantity),
        }
        return self.session.post(f"{self.base_url}/cart", data=data, timeout=5.0)

    def get_cart(self) -> requests.Response:
        return self.session.get(f"{self.base_url}/cart", timeout=5.0)

    def empty_cart(self) -> requests.Response:
        return self.session.post(f"{self.base_url}/cart/empty", timeout=5.0)

    def set_currency(self, currency_code: str) -> requests.Response:
        data = {"currency_code": currency_code}
        return self.session.post(f"{self.base_url}/setCurrency", data=data, timeout=5.0)

    def checkout(
        self,
        email: str,
        street_address: str,
        zip_code: int,
        city: str,
        state: str,
        country: str,
        credit_card_number: str,
        credit_card_cvv: int,
        credit_card_expiration_month: int,
        credit_card_expiration_year: int,
    ) -> requests.Response:
        data = {
            "email": email,
            "street_address": street_address,
            "zip_code": str(zip_code),
            "city": city,
            "state": state,
            "country": country,
            "credit_card_number": credit_card_number,
            "credit_card_cvv": str(credit_card_cvv),
            "credit_card_expiration_month": str(credit_card_expiration_month),
            "credit_card_expiration_year": str(credit_card_expiration_year),
        }
        return self.session.post(f"{self.base_url}/cart/checkout", data=data, timeout=10.0)
