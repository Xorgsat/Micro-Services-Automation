# ADR-006: Parallel Execution and Test Isolation Architecture

## Status
Accepted

## Context
Running a complete multi-tier test suite sequentially across gRPC services, integration flows, resilience experiments, and browser journeys can be time-consuming. However, parallelizing distributed tests risks severe cross-test state pollution (e.g. Test A empties the cart that Test B is actively placing an order from, or Test C kills a pod while Test D is asserting happy-path latency).

## Options Considered
1. **Strictly Sequential Execution:** Safe but slow.
2. **Uncoordinated Parallelism:** Running `pytest -n auto` blindly across all test directories. (Guaranteed flakiness due to shared state and destructive tests).
3. **Partitioned Parallel Execution with Session-Isolated Data Domains:**
   - Layer 1 (Service tests), Layer 2 (Contract tests), and Layer 3 (Read-only / isolated integration tests) run in parallel with worker-specific session identifiers.
   - Test data factories generate unique `user_id` / session IDs (e.g. `user-worker0-run123-uuid`), ensuring isolated Redis keys.
   - Destructive resilience tests (Layer 4) are marked `@pytest.mark.destructive` and strictly isolated into sequential execution phases.
   - Browser tests (Layer 5) use isolated browser contexts with separate cookie jars and independent session IDs.

## Decision
We adopt **Option 3 (Partitioned Parallel Execution with Session-Isolated Data Domains)**.
- Each parallel worker operates in an isolated data space.
- The Redis cart key is keyed by `user_id`, meaning two parallel tests with distinct user IDs will never collide in Redis.
- Destructive cluster operations (pod deletion, scale-to-zero) are sequestered into dedicated test suites that run sequentially with automatic health restoration guards.

## Consequences & Trade-offs
- **Positive:** Minimizes test run duration while achieving 0% state-induced flakiness.
- **Negative:** Requires strict discipline in test authoring: all test fixtures must use the session factory rather than hardcoded identifiers.
