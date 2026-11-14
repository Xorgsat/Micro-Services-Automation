# System Architecture: Google Online Boutique Under Test

## 1. Architectural Model

Online Boutique follows a cloud-native microservices architecture designed to showcase distributed system patterns, polyglot development, and Kubernetes orchestration:

```
                  +-------------------------------------------------+
                  |                 Ingress / User                  |
                  +-------------------------------------------------+
                                           | HTTP (Port 80/8080)
                                           v
                  +-------------------------------------------------+
                  |                  frontend (Go)                  |
                  |          Server-Side Rendered Edge UI           |
                  +-------------------------------------------------+
                                           |
          +--------------------------------+--------------------------------+
          | gRPC            | gRPC         | gRPC            | gRPC         | gRPC
          v                 v              v                 v              v
+------------------+ +-------------+ +-----------+ +---------------+ +-------------+
|  productcatalog  | |   currency  | |    cart   | | recommendation| |  adservice  |
|      (Go)        | |  (Node.js)  | | (C# .NET) | |    (Python)   | |   (Java)    |
+------------------+ +-------------+ +-----------+ +---------------+ +-------------+
          ^                 ^              |                 |
          |                 |              v TCP (6379)      | gRPC
          |                 |        +-----------+           |
          |                 |        | redis-cart|           |
          |                 |        |  (Redis)  |           |
          |                 |        +-----------+           |
          |                 |                                v
          |                 |                      +-------------------+
          |                 |                      |   productcatalog  |
          |                 |                      +-------------------+
          | gRPC            | gRPC
          |                 |
+---------------------------------------------------------------------------+
|                          checkoutservice (Go)                             |
|                           Saga Orchestrator                               |
+---------------------------------------------------------------------------+
          | gRPC                           | gRPC                     | gRPC
          v                                v                          v
+------------------+              +------------------+       +--------------+
|     payment      |              |     shipping     |       |    email     |
|    (Node.js)     |              |       (Go)       |       |   (Python)   |
+------------------+              +------------------+       +--------------+
```

## 2. Inbound and Outbound Interfaces

| Service | Protocols | Inbound Port | Dependencies | Role in Workflow |
|---|---|---|---|---|
| `frontend` | HTTP/1.1, HTTP/2 | 80 / 8080 | 7 gRPC services | UI Gateway & Session Coordinator |
| `cartservice` | gRPC (HTTP/2) | 7070 | `redis-cart:6379` | Cart CRUD via Redis |
| `productcatalogservice`| gRPC (HTTP/2) | 3550 | None | Product metadata & search |
| `currencyservice` | gRPC (HTTP/2) | 7000 | None | ISO-4217 currency conversions |
| `paymentservice` | gRPC (HTTP/2) | 50051 | None | Mock credit card charging |
| `shippingservice` | gRPC (HTTP/2) | 50051 | None | Quote estimation & tracking ID |
| `emailservice` | gRPC (HTTP/2) | 8080 (svc: 5000) | None | Mock order confirmation email |
| `checkoutservice` | gRPC (HTTP/2) | 5050 | 6 gRPC services | Multi-service checkout pipeline |
| `recommendationservice`| gRPC (HTTP/2) | 8080 | `productcatalogservice` | Product recommendations |
| `adservice` | gRPC (HTTP/2) | 9555 | None | Keyword-based ad banners |
| `redis-cart` | Redis RESP (TCP)| 6379 | None | Ephemeral session state storage |

## 3. Communication & Data Serialization
- **Internal RPC:** gRPC over HTTP/2 with binary Protocol Buffers (`demo.proto`).
- **External Web:** HTTP/1.1 delivering HTML5, CSS3, and JavaScript assets.
- **Cache Format:** Redis keys store raw Protobuf byte arrays (`cart.ToByteArray()`), eliminating JSON serialization overhead between .NET and Redis.

## 4. Architectural Boundaries and Fault Domains
1. **Edge Gateway Boundary (`frontend`):** Isolates the browser from internal gRPC service addresses and network topology.
2. **Persistence Boundary (`cartservice` -> `redis-cart`):** Isolates in-memory cart operations from storage failures.
3. **Checkout Orchestration Boundary (`checkoutservice`):** Linear synchronous orchestration of cart, catalog, currency, payment, shipping, and email.
4. **Third-Party Simulation Boundary (`paymentservice`, `emailservice`, `shippingservice`):** Simulates external SaaS payment gateways, logistics APIs, and transactional email providers.
