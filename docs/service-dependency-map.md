# Verified Microservices Dependency Map

This document establishes the verified dependency relationships, transport protocols, call patterns, and failure impacts across all services in Google Online Boutique.

---

## 1. Direct Dependency Matrix

| Source Service | Target Dependency | Protocol | Call Type | Criticality | Fallback Behavior on Failure |
|---|---|---|---|---|---|
| **frontend** | `productcatalogservice` | gRPC | Synchronous | **Critical** | Returns HTTP 500 error page |
| **frontend** | `currencyservice` | gRPC | Synchronous | **Critical** | Returns HTTP 500 error page |
| **frontend** | `cartservice` | gRPC | Synchronous | **Critical** | Returns HTTP 500 on cart operations |
| **frontend** | `checkoutservice` | gRPC | Synchronous | **Critical** | Returns HTTP 500 on checkout |
| **frontend** | `shippingservice` | gRPC | Synchronous | **Critical** | Returns HTTP 500 on cart view quote |
| **frontend** | `recommendationservice` | gRPC | Synchronous | **Non-Critical**| Catches error, logs warning, omits recs |
| **frontend** | `adservice` | gRPC | Synchronous (100ms) | **Non-Critical**| Catches error, logs warning, omits ads |
| **checkoutservice** | `cartservice` | gRPC | Synchronous | **Critical** | Fails checkout; returns `codes.Internal` |
| **checkoutservice** | `productcatalogservice` | gRPC | Synchronous | **Critical** | Fails checkout; returns `codes.Internal` |
| **checkoutservice** | `currencyservice` | gRPC | Synchronous | **Critical** | Fails checkout; returns `codes.Internal` |
| **checkoutservice** | `paymentservice` | gRPC | Synchronous | **Critical** | Fails checkout; returns `codes.Internal` |
| **checkoutservice** | `shippingservice` | gRPC | Synchronous | **Critical** | Fails checkout; returns `codes.Unavailable` |
| **checkoutservice** | `emailservice` | gRPC | Synchronous | **Non-Critical**| Catches error, logs warning, order completes |
| **cartservice** | `redis-cart` | TCP | Synchronous | **Critical** | Throws `codes.FailedPrecondition` |
| **recommendationservice**| `productcatalogservice` | gRPC | Synchronous | **Critical** | Recommendation generation fails |

---

## 2. In-Depth Dependency Topology

```
+----------------------------------------------------------------------------------------------------+
|                                         EDGE INGRESS                                               |
|                                        frontend (Go)                                               |
+----------------------------------------------------------------------------------------------------+
       |                  |                |                  |                  |             |
       | gRPC             | gRPC           | gRPC             | gRPC             | gRPC        | gRPC
       v                  v                v                  v                  v             v
+--------------+  +---------------+  +-----------+     +--------------+    +-----------+  +----------+
|productcatalog|  |currencyservice|  |cartservice|     |checkoutservic|    |recommendat|  | adservice|
+--------------+  +---------------+  +-----------+     +--------------+    +-----------+  +----------+
       ^                                   |                  |                  |
       |                                   | TCP              | gRPC             | gRPC
       |                                   v                  v                  v
       |                             +-----------+     [Cart, Catalog,     +-----------+
       |                             |redis-cart |      Currency, Ship,    |productcata|
       |                             +-----------+      Payment, Email]    +-----------+
       |                                                      |
       +------------------------------------------------------+
```

---

## 3. Storage and State Ownership

1. **Stateful Services:**
   - `cartservice`: Only service with persistent read/write state (delegated to `redis-cart`).
2. **Stateless Services:**
   - `frontend`, `checkoutservice`, `paymentservice`, `shippingservice`, `emailservice`, `adservice`.
3. **Static In-Memory Data Stores:**
   - `productcatalogservice`: Initializes `products.json` into memory on startup.
   - `currencyservice`: Reads exchange rates from `currency_conversion.json` into memory.

---

## 4. Cascading Failure Vulnerabilities

- **Currency Service Single Point of Failure:** Both browsing (`frontend`) and buying (`checkoutservice`) depend synchronously on `currencyservice`. If `currencyservice` crashes or slows down, all user-facing functionality halts immediately.
- **Shipping Service Checkout Failure (Uncompensated):** If `shippingservice` fails during `checkoutservice.PlaceOrder`, `paymentservice` has already charged the card, leaving the system in an inconsistent state with zero automated refund mechanism.
