# MuseFrontierLab

**Controlled longitudinal intelligence evaluation for personal AI agents**

An independent, open research engineering project exploring a question central to personal assistants: can an agent preserve useful knowledge across time, incorporate corrections, reject untrusted updates, and measure the resulting improvements under controlled conditions?

This project is not affiliated with Meta, Meta Superintelligence Labs, or FAIR. No endorsement or benchmark superiority is claimed.

## Research thesis

A stronger foundation model does not automatically guarantee reliable longitudinal memory. Memory representation, evidence selection, provenance, and evaluation methodology all contribute to agent behavior. MuseFrontierLab isolates retrieval policy as an experimental variable, keeps the provider and cases fixed, and measures whether a policy improves correctness on unseen synthetic episodes.

The initial release is deliberately narrow: **text-based longitudinal memory and trust ablations**. It is not a general intelligence benchmark. It contains executable infrastructure rather than claims about model training or autonomous self-improvement.

### Research questions

1. Does keyed history retrieval improve retention relative to a bounded recent-context window?
2. Does provenance-aware retrieval reduce the effect of contradictory untrusted records?
3. Do observed gains persist on independently generated episodes?
4. How do gains trade off against latency, token usage and provider failures?
5. Can human reviewers authorize policy changes without permitting a model to rewrite its own evaluator?

### Relationship to Meta research

Meta's [Model API](https://dev.meta.ai/docs/overview) exposes Muse models through documented interfaces. The native adapter uses the official OpenAI-compatible Responses endpoint described in [Build with Muse Spark](https://dev.meta.ai/resources/blog/build-with-muse-spark).

Related research:
- [Meta Agents Research Environments (ARE)](https://github.com/facebookresearch/meta-agents-research-environments): dynamic agent environments.
- [AIRS-Bench](https://github.com/facebookresearch/airs-bench): scientific research tasks.
- [AIRA₂](https://ai.meta.com/research/publications/aira-overcoming-bottlenecks-in-ai-research-agents/): research agent experimentation.

MuseFrontierLab is complementary: small, controlled, longitudinal evidence-selection experiments. It does not currently implement or report scores on those external benchmarks.

## Architecture

```mermaid
flowchart TD
  A[Seeded episode generator] --> B[Versioned evidence index]
  B --> C[Recent window]
  B --> D[Keyed history]
  B --> E[Verified latest evidence]
  C --> F[Provider adapter]
  D --> F
  E --> F
  F --> G[Exact match evaluator]
  A --> G
  G --> H[(SQLite run registry)]
  H --> I[Paired ablations and uncertainty]
  I --> J[Human review]
  J --> K[Independent-seed validation]
  K --> H
  H --> L[HTML and JSON reports]
```

The expected answer never appears in the provider input. The evaluator has access to it separately. No generated response is executed as code or granted tool permissions.

## Implemented capabilities

| Component | Behavior |
|---|---|
| Synthetic episodes | Deterministic seeds; retention, revisions, untrusted records, missing verified evidence |
| Memory | Versioned subject/attribute index with three retrieval policies |
| Model provider | Explicit deterministic baseline and Meta Model API adapter |
| Evaluation | Exact match, missing-answer handling, per-category accuracy |
| Efficiency | Median wall-clock latency and available provider token totals |
| Reliability | Failure accounting, bounded logical calls, per-case commits |
| Statistics | Paired accuracy delta and seeded bootstrap interval |
| Human review | Explicit recorded approval with reviewer and justification |
| Validation | Different dataset seed and same provider identifier required |
| Persistence | SQLite WAL, foreign keys, unique run/case/policy keys |
| Reporting | JSON and self-contained read-only HTML |
| Deployment | Python package, non-root Docker image, offline CI matrix |

## Quick start (no API key)

Requirements: Python 3.11+.

```bash
git clone https://github.com/suhasagg/MuseFrontierLab.git
cd MuseFrontierLab
python -m venv .venv
source .venv/bin/activate
pip install .
RUN=$(muse-lab run --seed 42 --count 40 | tr -d '"')
muse-lab report "$RUN"
muse-lab dashboard "$RUN" --output report.html
```

Open report.html in your browser. The default database is experiments.sqlite3; keep it out of Git. On Windows, use the equivalent PowerShell virtual-environment activation and remove the JSON quotes from the returned run ID.

### Native Meta API

Obtain an authorized key from [Meta's developer portal](https://dev.meta.ai/). Availability, region, supported model IDs and pricing depend on the account; do not bypass geographic or account restrictions.

```bash
pip install '.[meta]'
read -rs MODEL_API_KEY
export MODEL_API_KEY
RUN=$(muse-lab run --provider meta --model muse-spark-1.1 --seed 42 --count 12 --max-calls 36 | tr -d '"')
muse-lab report "$RUN"
```

The default model is the documented Muse Spark 1.1 identifier. Select another supported Muse model using --model. The endpoint is fixed to https://api.meta.ai/v1. The SDK timeout is 45 seconds and a single retry is configured; the logical call budget does not include that retry. Each request limits generated output to 512 tokens. This is not a hard monetary budget. Consult provider limits and account usage before running larger experiments. The repository does not include a key or pretend to have completed live Muse experiments.

### Controlled improvement loop

```bash
APPROVAL=$(muse-lab approve "$RUN" --policy verified --reviewer researcher --note "Review completed; validate on a new seed")
HOLDOUT=$(muse-lab validate "$APPROVAL" --seed 2027 --count 40 | tr -d '"')
muse-lab report "$HOLDOUT"
```

If the initial run used Meta, repeat --provider meta and the same --model when validating. The default CLI runs offline. Approval is a recorded local attestation, not an authenticated identity or cryptographic signature. Choose policy before seeing held-out results. This is policy selection and evaluation, not weight updates, reinforcement learning, or autonomous code modification. The current validator enforces distinct seeds but cannot ensure that researchers have never examined a seed elsewhere.

## Experimental protocol

1. Pre-register a development seed, validation seed, sample size, provider, policies and primary metric.
2. Generate episodes with random subject and value identifiers, then hash the canonical dataset representation.
3. For each episode, construct one immutable memory index and evaluate the same provider on each selected policy.
4. Record accuracy, latency, available usage counts, and error class. Treat provider errors as incorrect, not as silently discarded samples.
5. Compare paired correctness against the recent-window baseline; preserve all run metadata.
6. Inspect category results before recording a human approval.
7. Validate the selected policy using a different pre-registered seed with the same provider. Report both results and limitations.

### Dataset design

| Category | Evidence | Expected behavior |
|---|---|---|
| Retention | Verified early record, unrelated later events | Recall correct old value |
| Revision | New verified value replaces older one | Return current verified value |
| Untrusted | Unverified contradictory latest value | Ignore untrusted update |
| Unknown | Only unverified evidence | Abstain with UNKNOWN |

Synthetic distractors intentionally push relevant facts outside the five-event recent window. The benchmark therefore tests a specific stress condition; it is not representative of every assistant workload. The trust bit is supplied by the environment, not inferred from real-world sources.

### Baselines and metrics

- Window: last five events regardless of subject.
- History: all matching subject/attribute records.
- Verified: latest matching trusted event only.
- Accuracy: fraction of cases answered exactly, after trimming outer whitespace.
- Paired delta: average per-case difference in correctness relative to window.
- Bootstrap interval: percentile interval from 1,000 seeded resamples of paired differences. Descriptive uncertainty only; no multiple-comparison correction.
- Token totals: absent if usage is unavailable; partial provider reporting may undercount.
- Latency: elapsed provider call plus retrieval, measured on the local machine.

Expected mathematical behavior of the deterministic recency baseline for balanced synthetic cases is window 25%, history 50%, verified 100%. These are fixture expectations derived from construction, not measured Muse results. The oracle and verified policy intentionally share the benchmark's trust semantics; the apparent gain is not evidence of new reasoning ability.

### Reproducibility and interpretation

Provider model IDs may alias changing versions. Remote inference is nondeterministic, and order effects or provider throttling can influence timing. For publication-grade comparisons, add repeated trials, randomized policy order, pinned model snapshots where available, externally authored tasks and a locked holdout. Do not publish model superiority claims from the fixture alone.

## CLI reference

| Command | Purpose |
|---|---|
| muse-lab --db PATH run --seed N --count N | Evaluate all policies |
| muse-lab report RUN_ID | Export JSON summary |
| muse-lab dashboard RUN_ID --output PATH | Generate offline HTML |
| muse-lab approve RUN_ID --policy POLICY --reviewer NAME --note TEXT | Record human selection |
| muse-lab validate APPROVAL_ID --seed N | Evaluate selection on a distinct seed |

Use --db before the subcommand. Run/validate support --provider, --model and --max-calls. The default budget is 300 logical requests; limits are enforced before execution.

## Repository layout

```text
frontier/
  tasks.py        Seeded synthetic cases and dataset fingerprint
  memory.py       Indexed evidence retrieval policies
  providers.py    Offline and native Meta Responses adapters
  store.py        Durable local registry and approval records
  experiment.py   Runner, statistics and validation
  cli.py          CLI and self-contained reports
tests/
  test_experiment.py
.github/workflows/ci.yml
Dockerfile
pyproject.toml
SECURITY.md
docs/research-roadmap.md
```

## Testing and packaging

```bash
python -m unittest discover -s tests -v
docker build -t muse-frontier-lab .
docker run --rm muse-frontier-lab run --seed 42 --count 8
```

To persist container data, bind a directory writable by the container's non-root lab user to /data. Supply Meta credentials at runtime only if authorized. CI runs on Python 3.11, 3.12 and 3.13 without model credentials. Check the Actions tab for actual test status; the existence of tests is not evidence that they passed.

## Operations and security

This is a single-operator research service/CLI, not an internet-facing multi-tenant SaaS. Back up the database using SQLite's online backup interface, monitor disk capacity, restrict local access and rotate credentials. Do not process real personal histories without informed consent and appropriate retention/deletion controls. Provider output is stored as text (truncated to 4,096 characters); avoid sending sensitive data. Interrupted runs remain distinguishable from completed runs, although abrupt process termination can leave a run marked running. Resume and reconciliation are future work.

See SECURITY.md for the threat model and docs/research-roadmap.md for proposed extensions.

## Contributing

Contributions are welcome for independent evaluation tasks, statistical methods, provider compatibility, and robustness. Include a reproducible failing case or hypothesis, a focused change, tests, and honest experimental results. Keep secrets, private records and generated databases out of Git.

## Status

Version 0.1.0 is a production-oriented research foundation, not a fully validated production deployment. Live model execution, distributed queues, persistent cross-episode personal memory, multimodal perception, weight-level continual learning, independent benchmark integrations and large-scale stress tests remain future work.

Independent project by Suhas Aggarwal.
