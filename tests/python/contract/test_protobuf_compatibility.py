import pytest
import os
from framework.python.contracts.validator import ProtobufContractValidator

BASELINE_PATH = os.path.abspath("contracts/protobuf/demo.proto")
FIXTURES_DIR = os.path.abspath("contracts/compatibility")

def read_file(path: str) -> str:
    with open(path, "r") as f:
        return f.read()

@pytest.mark.contract
class TestProtobufContracts:
    """Validates Protobuf contract compatibility, breaking change detection, and schema evolution rules."""

    def test_baseline_schema_parses_successfully(self):
        """Verifies that the canonical demo.proto parses into valid messages and services."""
        content = read_file(BASELINE_PATH)
        messages, services = ProtobufContractValidator.parse_proto(content)

        assert len(messages) >= 15, "Expected at least 15 messages in demo.proto"
        assert len(services) == 9, "Expected exactly 9 services in demo.proto"

        # Verify key services exist
        assert "CartService" in services
        assert "CheckoutService" in services
        assert "PaymentService" in services
        assert "ShippingService" in services
        assert "CurrencyService" in services

    def test_compatible_schema_extension(self):
        """SCENARIO 1: Adding optional fields or new RPC methods must not break backwards compatibility."""
        baseline_content = read_file(os.path.join(FIXTURES_DIR, "valid_extended.proto"))
        # Compare valid_extended against a subset base
        base_subset = """
        syntax = "proto3";
        package hipstershop;
        service CartService {
            rpc AddItem(AddItemRequest) returns (Empty) {}
            rpc GetCart(GetCartRequest) returns (Cart) {}
            rpc EmptyCart(EmptyCartRequest) returns (Empty) {}
        }
        message CartItem {
            string product_id = 1;
            int32  quantity = 2;
        }
        message AddItemRequest { string user_id = 1; CartItem item = 2; }
        message EmptyCartRequest { string user_id = 1; }
        message GetCartRequest { string user_id = 1; }
        message Cart { string user_id = 1; repeated CartItem items = 2; }
        message Empty {}
        """
        violations = ProtobufContractValidator.compare(base_subset, baseline_content)
        assert len(violations) == 0, f"Expected 0 breaking changes, found: {violations}"

    def test_breaking_field_renumbered_detected(self):
        """SCENARIO 2: Changing a field tag number is a breaking binary change."""
        base_content = read_file(os.path.join(FIXTURES_DIR, "valid_extended.proto"))
        broken_content = read_file(os.path.join(FIXTURES_DIR, "breaking_field_renumbered.proto"))

        violations = ProtobufContractValidator.compare(base_content, broken_content)
        assert len(violations) > 0, "Expected contract validator to detect breaking field tag change"
        
        tag_violations = [v for v in violations if v.rule_id == "RULE-03" or v.rule_id == "RULE-01"]
        assert len(tag_violations) > 0, f"Expected RULE-01 or RULE-03 violation, got {violations}"

    def test_breaking_type_change_detected(self):
        """SCENARIO 3: Changing a field type (int32 -> string) causes deserialization failure."""
        base_content = """
        syntax = "proto3";
        package hipstershop;
        message CartItem {
            string product_id = 1;
            int32  quantity = 2;
        }
        """
        broken_content = read_file(os.path.join(FIXTURES_DIR, "breaking_type_changed.proto"))

        violations = ProtobufContractValidator.compare(base_content, broken_content)
        type_violations = [v for v in violations if v.rule_id == "RULE-02"]
        assert len(type_violations) == 1, f"Expected 1 RULE-02 type violation, got {violations}"
        assert "quantity" in type_violations[0].element_name

    def test_breaking_method_deleted_detected(self):
        """SCENARIO 4: Deleting an active RPC method from a service definition is a breaking change."""
        base_content = """
        syntax = "proto3";
        package hipstershop;
        service CartService {
            rpc AddItem(AddItemRequest) returns (Empty) {}
            rpc GetCart(GetCartRequest) returns (Cart) {}
            rpc EmptyCart(EmptyCartRequest) returns (Empty) {}
        }
        """
        broken_content = read_file(os.path.join(FIXTURES_DIR, "breaking_method_deleted.proto"))

        violations = ProtobufContractValidator.compare(base_content, broken_content)
        method_violations = [v for v in violations if v.rule_id == "RULE-04"]
        assert len(method_violations) == 1, f"Expected 1 RULE-04 method deletion violation, got {violations}"
        assert "EmptyCart" in method_violations[0].element_name
