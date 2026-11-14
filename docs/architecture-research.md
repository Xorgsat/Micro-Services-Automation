# Upstream Application Architecture Research & Verification Report

**System Under Test:** Google Cloud Platform Online Boutique  
**Upstream Repository:** `https://github.com/GoogleCloudPlatform/microservices-demo`  
**Verified Git Commit SHA:** `c7cb6d5bfd6ea3aed768634ebbcb98cb7a523712`  
**Inspection Date:** 2026-11-14  
**Author / Quality Architect:** Principal SDET / Distributed Systems Test Architect  

---

## 1. Executive Summary

This document presents empirical architectural findings from direct source code inspection, Protocol Buffer analysis, Kubernetes manifest verification, and runtime execution of Google's Online Boutique microservices application. 

Contrary to generic tutorials and conceptual diagrams, this research exposes the exact inter-service communication protocols, payload formats, failure modes, data persistence models, and architectural limitations inherent in the system. These findings form the foundational basis for the **Microservices Quality Engineering Framework**.

---

## 2. Verified Service Inventory & Responsibilities

Inspection of `/src` and `/kubernetes-manifests` confirmed 11 core application components plus Redis storage:

| Service Name | Source Language | Primary Responsibility | Inbound Protocol & Port | Downstream Dependencies | Data Storage |
|---|---|---|---|---|---|
| **frontend** | Go 1.22+ | Customer-facing Web UI & HTTP-to-gRPC edge gateway | HTTP: `8080` (ClusterIP: `80`) | `productcatalogservice`, `currencyservice`, `cartservice`, `recommendationservice`, `shippingservice`, `checkoutservice`, `adservice` | Ephemeral (Cookie-based session) |
| **cartservice** | C# (.NET 8.0) | User shopping cart storage & manipulation | gRPC: `7070` | `redis-cart:6379` | Remote Redis cache |
| **productcatalogservice**| Go 1.22+ | Product catalog read queries and category search | gRPC: `3550` | None | Read-only static JSON (`products.json`) |
| **currencyservice** | Node.js (TypeScript) | Currency exchange rate retrieval and conversion | gRPC: `7000` | None | Read-only static JSON (`currency_conversion.json`) |
| **paymentservice** | Node.js | Simulated credit card verification & transaction charge | gRPC: `50051` | None | Stateless mock (`simple-card-validator`) |
| **shippingservice** | Go 1.22+ | Shipping quote estimation & tracking ID generation | gRPC: `50051` | None | Stateless quote algorithm |
| **emailservice** | Python 3.11+ | Order confirmation email generation & mock delivery | gRPC: `8080` (mapped `5000:8080`) | None | Stateless mock (`DummyEmailService`) |
| **checkoutservice** | Go 1.22+ | Multi-service checkout transaction orchestrator | gRPC: `5050` | `cartservice`, `productcatalogservice`, `currencyservice`, `paymentservice`, `shippingservice`, `emailservice` | Stateless in-memory orchestration |
| **recommendationservice**| Python 3.11+ | Contextual product recommendation engine | gRPC: `8080` | `productcatalogservice` | In-memory catalog lookup |
| **adservice** | Java 21+ | Contextual advertising banner supplier | gRPC: `9555` | None | In-memory static map |
| **loadgenerator** | Python (Locust) | Synthetic user traffic generator | N/A (Egress only) | `frontend:80` | None |
| **redis-cart** | C (Redis 7 Alpine)| Distributed key-value store for user cart state | TCP: `6379` | None | In-memory with append-only log |

> **Note on `shoppingassistantservice`:** In recent commits, an experimental Gemini-backed shopping assistant service is included in `/src/shoppingassistantservice`, but it is disabled by default in standard deployment manifests and requires external Google Cloud AI credentials. It is treated as an optional component.

---

## 3. Communication Protocols and Protocol Buffer Analysis

All internal inter-service communication is strictly **gRPC over HTTP/2** using Protocol Buffers v3. 

### 3.1 Protocol Definition
- File: `protos/demo.proto`
- Package: `hipstershop`
- Go Package Target: `github.com/GoogleCloudPlatform/microservices-demo/hipstershop`

### 3.2 Service RPC Signatures

```protobuf
syntax = "proto3";
package hipstershop;

service CartService {
    rpc AddItem(AddItemRequest) returns (Empty) {}
    rpc GetCart(GetCartRequest) returns (Cart) {}
    rpc EmptyCart(EmptyCartRequest) returns (Empty) {}
}

service RecommendationService {
    rpc ListRecommendations(ListRecommendationsRequest) returns (ListRecommendationsResponse) {}
}

service ProductCatalogService {
    rpc ListProducts(Empty) returns (ListProductsResponse) {}
    rpc GetProduct(GetProductRequest) returns (Product) {}
    rpc SearchProducts(SearchProductsRequest) returns (SearchProductsResponse) {}
}

service ShippingService {
    rpc GetQuote(GetQuoteRequest) returns (GetQuoteResponse) {}
    rpc ShipOrder(ShipOrderRequest) returns (ShipOrderResponse) {}
}

service CurrencyService {
    rpc GetSupportedCurrencies(Empty) returns (GetSupportedCurrenciesResponse) {}
    rpc Convert(CurrencyConversionRequest) returns (Money) {}
}

service PaymentService {
    rpc Charge(ChargeRequest) returns (ChargeResponse) {}
}

service EmailService {
    rpc SendOrderConfirmation(SendOrderConfirmationRequest) returns (Empty) {}
}

service CheckoutService {
    rpc PlaceOrder(PlaceOrderRequest) returns (PlaceOrderResponse) {}
}

service AdService {
    rpc GetAds(AdRequest) returns (AdResponse) {}
}
```

### 3.3 Critical Data Types
- **`Money`**: Core representation of currency and value across services:
  ```protobuf
  message Money {
      string currency_code = 1; // 3-letter ISO 4217 code (e.g. "USD")
      int64 units = 2;          // Whole units
      int32 nanos = 3;          // 10^-9 units (-999,999,999 to +999,999,999)
  }
  ```
  *Validation finding:* If units > 0, nanos must be >= 0. In Go, the `money` helper package enforces arithmetic consistency.
- **`CreditCardInfo`**:
  ```protobuf
  message CreditCardInfo {
      string credit_card_number = 1;
      int32 credit_card_cvv = 2;
      int32 credit_card_expiration_year = 3;
      int32 credit_card_expiration_month = 4;
  }
  ```

---

## 4. In-Depth Service Dependency & Orchestration Analysis

### 4.1 Frontend Edge Orchestration
The frontend serves server-rendered HTML using Go templates. It acts as an API gateway for browser interactions:
- User identity is maintained via HTTP cookie: `shop_session-id` (UUIDv4).
- The `shop_session-id` value is propagated to backend gRPC services as `user_id`.
- **Degradation Semantics:**
  - `adservice` failure: **Non-critical**. Caught in `chooseAd()`, logged as warning, ad section omitted from HTML.
  - `recommendationservice` failure: **Non-critical**. Caught in `getRecommendations()`, logged as warning, omitted from HTML.
  - `productcatalogservice` failure: **Critical**. Triggers HTTP 500 error page.
  - `currencyservice` failure: **Critical**. Triggers HTTP 500 error page.
  - `cartservice` failure: **Critical**. Triggers HTTP 500 error page on cart views/mutation.

### 4.2 Checkout Service Distributed Workflow
The `PlaceOrder` RPC in `checkoutservice/main.go` implements a sequential orchestration pipeline:

```
[Client] ──> CheckoutService.PlaceOrder(req)
                 │
                 ├── 1. cs.getUserCart(userID) [gRPC -> CartService.GetCart]
                 │        └── Cart retrieved from Redis
                 │
                 ├── 2. cs.prepOrderItems(cartItems, userCurrency)
                 │        ├── Loop over each CartItem:
                 │        │     ├── gRPC -> ProductCatalogService.GetProduct(id)
                 │        │     └── gRPC -> CurrencyService.Convert(price, userCurrency)
                 │        └── Returns []*OrderItem
                 │
                 ├── 3. cs.quoteShipping(address, cartItems)
                 │        ├── gRPC -> ShippingService.GetQuote(address, cartItems) (USD)
                 │        └── gRPC -> CurrencyService.Convert(shippingUSD, userCurrency)
                 │
                 ├── 4. Total Calculation
                 │        └── Sum(shippingCost, Sum(item.Cost * item.Quantity))
                 │
                 ├── 5. cs.chargeCard(total, creditCard)
                 │        └── gRPC -> PaymentService.Charge(total, creditCard)
                 │        [IF FAILS -> RETURN INTERNAL ERROR: TRANSACTION HALTS]
                 │
                 ├── 6. cs.shipOrder(address, cartItems)
                 │        └── gRPC -> ShippingService.ShipOrder(address, cartItems)
                 │        [IF FAILS -> RETURN UNAVAILABLE: CRITICAL DEFECT: NO PAYMENT REFUND]
                 │
                 ├── 7. cs.emptyUserCart(userID)
                 │        └── gRPC -> CartService.EmptyCart(userID)
                 │        [ERROR IS IGNORED `_ = cs.emptyUserCart(...)`]
                 │
                 ├── 8. cs.sendOrderConfirmation(email, orderResult)
                 │        └── gRPC -> EmailService.SendOrderConfirmation(email, orderResult)
                 │        [ERROR IS LOGGED AS WARN, DOES NOT FAIL ORDER]
                 │
                 └── 9. Return PlaceOrderResponse(orderResult)
```

---

## 5. Persistence, State, and Concurrency Realities

### 5.1 Cart Storage (`cartservice`)
- `cartservice` delegates to `RedisCartStore` using Microsoft `IDistributedCache`.
- Key structure: Key = `userId`, Value = serialized Protobuf bytes of `hipstershop.Cart`.
- **Concurrency Analysis:** 
  `AddItemAsync` fetches the proto byte array from Redis, deserializes in application memory, mutates the array, and writes back (`SetAsync`).
  *Finding:* There are **no Redis locks, transactions (MULTI/EXEC), or atomic operations**. Concurrent additions for the same `userId` suffer from classical **lost update race conditions**.
- **Error Handling:** When Redis is unreachable, `cartservice` throws `RpcException(StatusCode.FailedPrecondition, "Can't access cart storage")`.

### 5.2 Order Persistence
- **No Order Database Exists.** Neither `checkoutservice` nor `frontend` writes orders to any persistent database.
- `order_id` is an ephemeral UUID generated in-memory (`uuid.NewUUID()`).
- Once the response is sent to the client, order details exist only in application logs and trace spans.

### 5.3 Payment Simulation (`paymentservice`)
- Validates card using `simple-card-validator`.
- Strictly enforces:
  - Card type must be `visa` or `mastercard` (AMEX, Diners Club throw `UnacceptedCreditCard` with code 400).
  - Expiration year and month must be future.
- Generates mock `transaction_id` using `uuidv4()`.

---

## 6. Timeouts, Retries, and Fault Propagation

### 6.1 Timeouts in Upstream Code
- Frontend to `adservice`: **100ms explicit timeout** (`context.WithTimeout(ctx, 100*time.Millisecond)` in `rpc.go`).
- Profiler / gRPC initialization: 3-second dial timeout.
- **All other RPCs:** Inherit root context without explicit client timeout! If a downstream service hangs, the calling service blocks until HTTP client/server timeout occurs.

### 6.2 Retries in Upstream Code
- **No application-level gRPC retries exist** in the microservices code. If any downstream gRPC request drops or fails, it fails immediately to the caller.
- Only the Stackdriver Profiler initialization contains a retry loop (1 to 3 retries).

### 6.3 Idempotency Matrix
| RPC Call | Idempotent? | Actual Observed Behaviour |
|---|---|---|
| `CartService.AddItem` | **No** | Appends quantity; repeated calls accumulate items. |
| `CartService.GetCart` | **Yes** | Read-only cache fetch. |
| `CartService.EmptyCart` | **Yes** | Overwrites key with empty cart proto. |
| `ProductCatalogService.*`| **Yes** | Read-only in-memory lookups. |
| `CurrencyService.Convert` | **Yes** | Deterministic pure math conversion. |
| `PaymentService.Charge` | **No** | Generates new UUID transaction ID every call. |
| `ShippingService.GetQuote`| **Yes** | Deterministic quote based on item count. |
| `ShippingService.ShipOrder`| **No (Structurally yes)** | Generates deterministic tracking ID from address hash, but represents fulfillment action. |
| `CheckoutService.PlaceOrder`| **No** | Repeated execution causes duplicate charges and empties already-cleared cart. |

---

## 7. Observability and Instrumentation Baseline

### 7.1 Tracing
- OpenTelemetry Go SDK (`go.opentelemetry.io/otel`) is present in `frontend` and `checkoutservice`.
- Environment variable: `COLLECTOR_SERVICE_ADDR` points to OTel Collector (e.g. `opentelemetry-collector:4317`).
- `shippingservice` and `adservice` have placeholder comments: `// TODO(arbrown) Implement OpenTelemetry tracing`.
- Tracing is disabled by default unless `ENABLE_TRACING=1` or `COLLECTOR_SERVICE_ADDR` is provided.

### 7.2 Structured Logging
- Go services (`frontend`, `checkoutservice`, `shippingservice`) use `logrus` with JSON formatting:
  `{"timestamp": "...", "severity": "info", "message": "..."}`.
- Node services use `pino`.
- Python services use custom JSON formatters in `logger.py`.

### 7.3 Health Checks
- All gRPC services implement standard `grpc.health.v1.Health` checking protocol.
- `Check` RPC returns `SERVING`.
- `Watch` RPC is unimplemented across all services (`status.Errorf(codes.Unimplemented)`).
- Frontend exposes HTTP `/_healthz` returning string `"ok"`.

---

## 8. Verified Architectural Flaws & Failure Boundaries (Test Targets)

1. **Dual-Phase Partial Failure (Lack of Compensation):**
   In `checkoutservice/main.go`, `PaymentService.Charge()` is executed before `ShippingService.ShipOrder()`. If `ShipOrder` fails with `codes.Unavailable`, the checkout method returns an error to the user, **but the credit card has already been charged, and no refund call is made**.
2. **Ignored Cart Cleanup Error:**
   `_ = cs.emptyUserCart(ctx, req.UserId)` ignores errors. If Redis is down during cleanup, checkout succeeds, but the cart remains full, leading to customer confusion and potential duplicate orders.
3. **Empty Cart Checkout Vulnerability:**
   `checkoutservice.PlaceOrder` does not validate if `cartItems` is non-empty. An order with 0 items can be successfully charged (for shipping fees) and completed.
4. **Race Condition in Cart Mutation:**
   Absence of atomic Redis operations in `cartservice` allows concurrent requests to overwrite item counts.
5. **Cascading Failure from Currency Service:**
   Even though `currencyservice` performs static math, any outage or latency immediately cascades to bring down both `frontend` (product browsing) and `checkoutservice` (checkout pricing).

---

## 9. Deployment Feasibility & Environment Selection

1. **Docker Compose:** No upstream `docker-compose.yaml` exists. Attempting to maintain an ad-hoc compose file drifts from the canonical Kubernetes manifests.
2. **Kubernetes via Kind:** Official manifests in `release/kubernetes-manifests.yaml` and `kubernetes-manifests/` specify container images from `us-central1-docker.pkg.dev/online-boutique-ci/microservices-demo/*:v0.10.7`. These multi-arch images pull and execute seamlessly on modern Linux and macOS (Apple Silicon / ARM64 and x86_64).
3. **Target Decision:** **Kind (Kubernetes in Docker)** is selected as the canonical deployment environment, matching production Kubernetes manifests, service definitions, ports, and health probes without paid cloud dependencies.
