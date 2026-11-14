# Distributed Quality Engineering Risk Register

This risk register analyzes failure modes across Google Online Boutique's distributed architecture. It ranks risks by business impact, likelihood, dependency criticality, and customer visibility to drive the testing strategy.

---

## Risk Prioritization Matrix

| Risk ID | Failure Domain | Impact | Likelihood | Criticality | Detection Layer | Priority Rank |
|---|---|---|---|---|---|---|
| **RSK-01** | Checkout Partial Failure (No Refund) | CRITICAL | HIGH | High | Layer 3 & 4 (Integration/Resilience) | **P1 (Highest)** |
| **RSK-02** | Payment Service Failure Handling | CRITICAL | MEDIUM | High | Layer 1, 3 & 4 | **P1** |
| **RSK-03** | Cart Data Loss / Race Conditions | HIGH | MEDIUM | High | Layer 1 & 3 (Concurrency/State) | **P2** |
| **RSK-04** | Shipping Service Outage & Quote Drift | HIGH | MEDIUM | Medium | Layer 1 & 3 | **P2** |
| **RSK-05** | Currency Conversion Inconsistency | HIGH | LOW | High | Layer 1, 2 & 5 | **P3** |
| **RSK-06** | Product Catalog Outage / Corrupt Schema| HIGH | LOW | High | Layer 1 & 2 (Contract) | **P3** |
| **RSK-07** | Email Notification Outage | LOW | MEDIUM | Low | Layer 3 | **P4** |
| **RSK-08** | Recommendation / Ad Service Outages | NEGLIGIBLE| MEDIUM | Low | Layer 1 & 5 | **P5 (Lowest)** |

---

## Detailed Risk Assessments

### RSK-01: Checkout Partial Failure & Lack of Compensation
- **Description:** `checkoutservice` charges payment via `PaymentService.Charge()` before calling `ShippingService.ShipOrder()`. If shipping fails, checkout returns an error, but the payment is never refunded.
- **Affected Services:** `checkoutservice`, `paymentservice`, `shippingservice`, `frontend`
- **Failure Consequence:** Customer is charged money without receiving an order or shipment tracking ID. Critical financial and reputation impact.
- **Existing Upstream Mitigation:** None in source code.
- **Validation Scenario:** `tests/python/resilience/dependency_failure/test_checkout_shipping_failure.py`
- **Evidence Required:** Payment transaction ID generated in logs, shipping returns `codes.Unavailable`, checkout returns error, no refund call exists in protocol.
- **Residual Risk:** High architectural debt in upstream codebase.

---

### RSK-02: Payment Failure Handling & False Positives
- **Description:** Failure in payment validation (expired card, invalid CVV, unsupported AMEX card) must fail fast and never produce a false successful order.
- **Affected Services:** `checkoutservice`, `paymentservice`, `frontend`
- **Failure Consequence:** Orders placed with invalid payment instruments, or false order confirmations shown to customers.
- **Existing Upstream Mitigation:** `paymentservice` throws `CreditCardError` (code 400); `checkoutservice` returns `codes.Internal`.
- **Validation Scenario:** `tests/python/service/payment/test_payment_service.py` and `tests/python/integration/checkout/test_checkout_payment_failures.py`
- **Evidence Required:** Negative assertion verifying zero `OrderResult` returned when payment returns error.
- **Residual Risk:** Upstream treats all payment errors as `codes.Internal` rather than passing through `codes.InvalidArgument`.

---

### RSK-03: Cart State Loss & Concurrent Update Races
- **Description:** `cartservice` read-modify-write cycle in `RedisCartStore` lacks distributed locking or Redis atomic transactions. Concurrent `AddItem` calls from multiple tabs/devices can overwrite cart items.
- **Affected Services:** `cartservice`, `redis-cart`
- **Failure Consequence:** Silent cart item loss, incorrect quantities during checkout.
- **Existing Upstream Mitigation:** None.
- **Validation Scenario:** `tests/python/service/cart/test_cart_concurrency.py`
- **Evidence Required:** Rapid concurrent additions demonstrating update race vs single sequential additions.
- **Residual Risk:** Upstream design limitation.

---

### RSK-04: Shipping Quote & Shipment Failure
- **Description:** Shipping costs must be deterministic and accurately converted to user currency. Outage of `shippingservice` blocks checkout completely.
- **Affected Services:** `shippingservice`, `checkoutservice`, `currencyservice`, `frontend`
- **Failure Consequence:** Complete inability of customers to complete checkout.
- **Existing Upstream Mitigation:** None; checkout relies strictly on shipping availability.
- **Validation Scenario:** `tests/python/service/shipping/test_shipping_service.py` and `tests/python/resilience/dependency_failure/test_shipping_down.py`
- **Evidence Required:** gRPC status code `Unavailable`, checkout abort verification.
- **Residual Risk:** Low after timeout and fallback monitoring.

---

### RSK-05: Currency Conversion Rounding & Inconsistency
- **Description:** Money messages use `units` (int64) and `nanos` (int32). Inconsistent conversion or sign mismatch can lead to negative or corrupted prices displayed to customers.
- **Affected Services:** `currencyservice`, `frontend`, `checkoutservice`
- **Failure Consequence:** Incorrect pricing displayed on UI, discrepancy between catalog price and charged checkout total.
- **Existing Upstream Mitigation:** Go `money` arithmetic package asserts units and nanos signs match.
- **Validation Scenario:** `tests/python/service/currency/test_currency_service.py` and `tests/playwright/tests/currency.spec.ts`
- **Evidence Required:** Cross-currency precision comparison, conversion equality across 15+ supported currencies.
- **Residual Risk:** Low.

---

### RSK-06: Product Catalog Schema Evolution & Field Deletion
- **Description:** Updating `Product` fields or deleting catalog RPC methods breaks frontend and checkout deserialization.
- **Affected Services:** `productcatalogservice`, `frontend`, `checkoutservice`, `recommendationservice`
- **Failure Consequence:** Entire application displays HTTP 500 error page.
- **Existing Upstream Mitigation:** Protocol Buffer binary backward compatibility.
- **Validation Scenario:** `tests/python/contract/test_protobuf_compatibility.py`
- **Evidence Required:** Contract compatibility suite detecting breaking tag changes and removed methods.
- **Residual Risk:** Very low with automated CI contract gates.

---

### RSK-07: Email Notification Failure
- **Description:** Email service outage or SMTP network timeout during order placement.
- **Affected Services:** `emailservice`, `checkoutservice`
- **Failure Consequence:** Customer does not receive order confirmation email.
- **Existing Upstream Mitigation:** `checkoutservice` catches email error and logs warning without aborting the order.
- **Validation Scenario:** `tests/python/integration/checkout/test_checkout_email_resilience.py`
- **Evidence Required:** Order succeeds with valid `order_id` even when `emailservice` is completely stopped.
- **Residual Risk:** Negligible; graceful degradation is already architected upstream.

---

### RSK-08: Recommendation and Ad Service Outages
- **Description:** Failure of contextual ads or recommendation algorithms.
- **Affected Services:** `adservice`, `recommendationservice`, `frontend`
- **Failure Consequence:** Missing recommendations or banner ads on frontend.
- **Existing Upstream Mitigation:** Frontend catches errors with 100ms timeout for ads and logs warnings. Core browsing is unaffected.
- **Validation Scenario:** `tests/python/resilience/dependency_failure/test_ad_recs_degradation.py`
- **Evidence Required:** Frontend returns HTTP 200 with valid product catalog and clean UI despite ad/recs down.
- **Residual Risk:** Negligible.
