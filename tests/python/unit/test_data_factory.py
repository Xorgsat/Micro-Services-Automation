import pytest
from framework.python.data.factories import TestDataFactory

@pytest.mark.unit
class TestDataFactories:
    """Validates test data generator rules, isolation guarantees, and schema consistency."""

    def test_user_id_generation_is_unique_and_parallel_safe(self):
        ids = {TestDataFactory.generate_user_id() for _ in range(100)}
        assert len(ids) == 100, "Expected 100 distinct generated user IDs"
        for uid in ids:
            assert uid.startswith("qe_")
            assert len(uid) > 10

    def test_execution_id_format(self):
        eid = TestDataFactory.generate_execution_id()
        assert eid.startswith("qe-run-")
        assert len(eid) == 15

    def test_valid_credit_cards_structure(self):
        visa = TestDataFactory.get_valid_visa_card()
        assert visa.credit_card_number.startswith("4")
        assert len(visa.credit_card_number) == 16
        assert visa.credit_card_expiration_year >= 2026
        assert 1 <= visa.credit_card_expiration_month <= 12

        mc = TestDataFactory.get_valid_mastercard()
        assert mc.credit_card_number.startswith("5")
        assert len(mc.credit_card_number) == 16

    def test_invalid_credit_cards_structure(self):
        amex = TestDataFactory.get_unsupported_amex_card()
        assert amex.credit_card_number.startswith("3")

        expired = TestDataFactory.get_expired_card()
        assert expired.credit_card_expiration_year < 2026

    def test_known_catalog_product_ids_not_empty(self):
        products = TestDataFactory.get_known_catalog_product_ids()
        assert len(products) >= 6
        assert "OLJCESPC7Z" in products

    def test_shipping_address_validity(self):
        addr = TestDataFactory.get_standard_shipping_address()
        assert addr.country == "USA"
        assert addr.zip_code == 94043
