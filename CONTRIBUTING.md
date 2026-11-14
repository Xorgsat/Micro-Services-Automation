# Contributing to Microservices Quality Engineering

## 1. Quality Standards
All contributions must adhere to our 5-layer testing strategy:
- Service-level assertions must use real gRPC stubs against compiled Protocol Buffer definitions.
- New test data must be generated using `TestDataFactory` to guarantee parallel test isolation.
- Do not introduce artificial HTTP mocks for internal gRPC services.
- Always include diagnostic capture tags and service labels.

## 2. Pull Request Verification Checklist
Before submitting a pull request, ensure:
1. `make test-unit` passes 100%.
2. `make test-contract` passes 100% with zero unapproved breaking schema changes.
3. Code is formatted and passes type checks:
   - Python: `ruff check` and `mypy` clean.
   - TypeScript: `npx tsc --noEmit` clean.
4. If modifying Kubernetes manifests, test deployment on Kind using `make env-up`.
