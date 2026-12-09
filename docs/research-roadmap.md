# Research roadmap

## Phase 1 — Controlled memory ablations (implemented foundation)
Seeded synthetic episodes, exact-match evaluator, native Meta API adapter, paired comparison, explicit human approval, independent-seed validation.

## Phase 2 — Longitudinal benchmark realism
Build independently authored multi-session episodes with delayed corrections, explicit deletion requests, ambiguous source reliability and distracting conversations. Introduce test-set access controls and independent annotators. Measure retention curves, correction latency, abstention quality and forgetting after deletion.

## Phase 3 — Persistent personal memory
Implement consent-bound episodic storage, provenance graphs, versioning, deletion propagation, retention policies and cross-session retrieval. Compare semantic, graph and lexical retrieval using a fixed model and equal budgets. Add contradiction explanations.

## Phase 4 — Human–AI co-improvement
Introduce bounded candidate policy search, independent evaluator service, signed reviewer decisions, immutable validation data and rollback. Compare against static baselines. No automatic production promotion or unrestricted self-modification.

## Phase 5 — Multimodal and external benchmarks
Build authorized adapters for image/audio evidence and Meta ARE scenarios. Evaluate external benchmarks without changing their official metrics. Publish dataset versions, model IDs and reproducibility scripts. Compare multimodal memory under matched compute budgets.

## Phase 6 — Distributed operations
Introduce PostgreSQL, durable work queues, leases, idempotency, tenant isolation, quota accounting, observability, load shedding, checkpoint/recovery and authenticated dashboards. Establish SLOs after actual load tests.

## Research release criteria
Publish negative as well as positive outcomes. Separate synthetic fixture results from real model outcomes. Include ablations, uncertainty, cost, limitations and exact reproduction instructions. Never present roadmap capabilities as shipped features.
