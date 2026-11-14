# ADR-002: Protobuf Schema Compatibility vs. Pact for Contract Testing

## Status
Accepted

## Context
Online Boutique uses gRPC and Protocol Buffers v3 exclusively for internal inter-service RPC communication (`demo.proto`). Contract testing is required to prevent consumers and providers from drifting or deploying breaking changes. 

In the testing industry, Pact is frequently cited as the default consumer-driven contract testing tool. However, Pact was historically conceived for HTTP/REST JSON APIs. While Pact has introduced protobuf plugins, gRPC schemas already provide strong type definitions, binary encoding rules, and formal backwards compatibility principles (e.g. proto field tag numbering, type preservation, enum reservation).

## Options Considered
1. **Pact for all services:** Force-fitting HTTP-style Pact mocks or running experimental Pact-Protobuf plugins across all 11 polyglot services.
2. **Protobuf Binary Compatibility & Schema Evolution Rule Verification:** Utilizing standard protobuf descriptor validation, wire-format parsing checks, and AST rule verification (field tag renumbering, field type alterations, method removals, enum modifications).
3. **Hybrid Approach:** 
   - Protocol Buffer schema compatibility verification and isolated fixture mutation tests for all internal gRPC interfaces.
   - HTTP boundary verification for the public edge API (frontend).

## Decision
We adopt **Option 3 (Hybrid Approach)** with primary emphasis on **Protobuf Schema Compatibility & Wire Compatibility Engine**:
1. Internal gRPC services are governed by `demo.proto`. We implement automated contract compatibility rules:
   - Field numbers cannot be reassigned or altered.
   - Field data types cannot change incompatibly (e.g., string to int, or int32 to int64 wire mismatch).
   - RPC service methods cannot be deleted without deprecation cycles.
   - Required business fields cannot be omitted by providers.
   - Isolated mutant fixtures verify that breaking changes are caught deterministically in CI.
2. We do not claim full consumer-driven contract testing (CDCT) where only schema checks are performed; we explicitly document that schema compatibility validates syntactic wire compatibility, while live integration tests validate behavioral contracts.

## Consequences & Trade-offs
- **Positive:** Works natively with standard Protocol Buffers v3. Fast, reproducible in CI without external Pact Broker infrastructure.
- **Negative:** Schema compatibility alone does not verify subtle business payload expectations (e.g., specific string format of a tracking ID), which must be covered in Layer 3 integration tests.
