# Test Data Management & Session Isolation Architecture

## 1. Test Data Isolation Problem Statement

In distributed microservices, test flakiness is overwhelmingly caused by shared mutable state. Online Boutique stores user carts in Redis using the key pattern `userId`. If multiple concurrent tests share the same user ID (e.g., hardcoded `"test-user"`), Test A's checkout will empty Test B's cart midway through assertions.

Similarly, browser automation tests that do not manage cookies will share sessions, leading to unpredictable cart contents and race conditions.

---

## 2. Test Data Generation Architecture

The framework provides centralized data factories (`framework/python/data/factories.py`) adhering to strict deterministic isolation rules:

### 2.1 Dynamic Session & User Isolation
- Every test generates a cryptographically random, namespaced identifier:
  `user_id = f"qe_{worker_id}_{scenario}_{uuid.uuid4().hex[:8]}"`
- In Playwright, each test context injects its own isolated `shop_session-id` cookie, ensuring zero shared state between browser instances.

### 2.2 Canonical Test Payloads
- **Valid Credit Cards:**
  - Visa: `4111 1111 1111 1111` (CVV: `123`, Expiration: `2030/12`)
  - MasterCard: `5100 0000 0000 0000` (CVV: `456`, Expiration: `2030/10`)
- **Invalid Credit Cards for Negative Testing:**
  - American Express: `3400 0000 0000 000` (Triggers `UnacceptedCreditCard`)
  - Expired Card: `4111 1111 1111 1111` (Expiration: `2020/01` - Triggers `ExpiredCreditCard`)
  - Malformed Card: `9999 9999 9999 9999` (Triggers `InvalidCreditCard`)
- **Standard Shipping Address:**
  ```python
  Address(
      street_address="1600 Amphitheatre Parkway",
      city="Mountain View",
      state="CA",
      country="USA",
      zip_code=94043
  )
  ```
- **Known Catalog Product IDs:**
  - `OLJCESPC7Z`: Sunglasses ($19.99 USD)
  - `66VCHSJNUP`: Tank Top ($18.99 USD)
  - `1YMWWN1N4O`: Watch ($109.99 USD)
  - `L9ECAV7KIM`: Terrarium ($36.45 USD)

---

## 3. Automated Setup & Teardown Lifecycle
- **Cart Fixture:** Pre-populates cart with required items and returns user ID.
- **Teardown Hook:** Explicitly invokes `CartService.EmptyCart(user_id)` upon test completion in a `finally` block to prevent Redis memory bloat during high-throughput test runs.
