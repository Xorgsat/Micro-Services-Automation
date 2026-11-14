# Continuous Integration & Delivery (CI/CD) Quality Gates

## 1. Quality Pipeline Architecture

The testing framework integrates five distinct GitHub Actions pipelines designed around progressive risk reduction:

```
[PR Creation]
     │
     ├── 1. quality-checks.yml (Python/TS Lint, Types, Unit, Fast Contract Tests) [~2m]
     │        └── Gate: 100% Pass Required
     │
     ├── 2. contract-tests.yml (Protobuf Backward Compatibility & Mutant Checks)  [~2m]
     │        └── Gate: Zero Breaking Changes Allowed
     │
     ├── 3. integration-tests.yml (Kind Cluster + Online Boutique + Live gRPC)     [~6m]
     │        └── Gate: 100% Critical Integration Flows Pass
     │
     └── 4. e2e-tests.yml (Playwright E2E Browser Journeys + UI/API Cross-Check)   [~5m]
              └── Gate: Critical Customer Journeys Verified

[Scheduled / Nightly / Manual Dispatch]
     │
     └── 5. resilience-tests.yml (Fault Injection, Pod Crashes, MTTR Tracking)     [~8m]
              └── Gate: Graceful Degradation & Full Recovery Validated
```

---

## 2. Measurable Quality Gates

| Quality Gate | Condition | Enforcement Method | Failure Action |
|---|---|---|---|
| **Syntax & Typing** | `ruff`, `mypy`, `tsc --noEmit` clean | Pipeline 1 | Block PR merge |
| **Contract Immutability** | No unapproved proto field renumbering or removals | Pipeline 2 | Block PR merge |
| **Live Integration** | All 8 inter-service integration flows pass on Kind | Pipeline 3 | Block PR merge |
| **Customer Journey** | Zero regressions on Product View, Cart, and Checkout | Pipeline 4 | Block PR merge |
| **Resilience & Chaos** | MTTR < 30s after pod restart; no false orders on payment down | Pipeline 5 | Trigger Slack/Pager alert |
| **Flakiness Threshold** | Any test requiring retries to pass is flagged FLAKY | All Pipelines | File flakiness defect ticket |
