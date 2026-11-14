# Protobuf Contract Testing Strategy & Compatibility Architecture

## 1. Overview and Problem Statement

In microservices architectures communicating over gRPC, Protocol Buffers (`.proto` files) define the service contracts. A breaking schema change deployed to a provider service can silently corrupt downstream consumers or trigger immediate runtime deserialization errors.

While HTTP/JSON microservices frequently employ Pact for consumer-driven contracts, Protocol Buffers natively implement binary wire-format rules. Therefore, our contract testing architecture focuses on:
1. **Binary Wire Backward Compatibility:** Enforcing Protobuf schema evolution rules.
2. **Schema Incompatibility Detection:** Automated validation of field tag immutability, type changes, and method removals.
3. **Consumer/Provider Compatibility Verification:** Running automated checks across real compiled descriptors.

---

## 2. Protobuf Compatibility Rules Enforced

The contract testing engine validates schemas against 7 core rules:

| Rule ID | Category | Rule Description | Severity |
|---|---|---|---|
| **RULE-01** | Tag Immutability | A field number (tag) cannot be reassigned or renumbered. | **BREAKING** |
| **RULE-02** | Type Compatibility | Field types cannot be modified incompatibly (e.g., `string` to `int32`, `int32` to `bytes`). | **BREAKING** |
| **RULE-03** | Field Deletion | Fields cannot be deleted without being marked `reserved` to prevent reuse. | **BREAKING** |
| **RULE-04** | Method Preservation | An RPC method cannot be deleted from an active service definition. | **BREAKING** |
| **RULE-05** | Enum Evolution | Enum numeric values cannot be changed or reordered. | **BREAKING** |
| **RULE-06** | Package / Service Name | Service names and packages cannot be renamed. | **BREAKING** |
| **RULE-07** | Repeated Field Rule | A scalar field cannot be changed to a `repeated` field (wire mismatch). | **BREAKING** |

---

## 3. Test Fixtures and Compatibility Test Matrix

To prove that the contract testing engine catches breaking changes, we maintain isolated mutant proto fixtures in `contracts/compatibility/`:

1. **`valid_extended.proto` (Compatible):**
   - Adds new optional fields with fresh unused tag numbers.
   - Adds new RPC methods.
   - *Expected:* PASSES contract validation.
2. **`breaking_field_renumbered.proto` (Incompatible):**
   - Changes `product_id = 1` to `product_id = 10`.
   - *Expected:* FAILS with Tag Renumbered error.
3. **`breaking_type_changed.proto` (Incompatible):**
   - Changes `quantity` from `int32` to `string`.
   - *Expected:* FAILS with Incompatible Type change error.
4. **`breaking_method_deleted.proto` (Incompatible):**
   - Deletes `EmptyCart` RPC from `CartService`.
   - *Expected:* FAILS with Removed RPC Method error.

---

## 4. Contract Ownership and CI/CD Enforcement

- **Contract Repository:** The authoritative contract is maintained in `contracts/protobuf/demo.proto`.
- **CI Enforcement:** The `contract-tests.yml` pipeline compiles the baseline schema and compares candidate schemas before any deployment. If any breaking change is detected without an explicit major version increment, the pull request is rejected.
