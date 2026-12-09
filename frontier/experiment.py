"""Bounded experiments, paired ablations, held-out validation and uncertainty."""
import random
import statistics
import time
import uuid
import json
from . import __version__, store
from .memory import Memory, POLICIES
from .tasks import dataset, fingerprint

def run(db, provider, seed, count, policies=POLICIES, max_calls=300):
    policies = tuple(policies)
    if not policies or len(set(policies)) != len(policies) or set(policies) - set(POLICIES):
        raise ValueError("invalid policies")
    if count * len(policies) > max_calls or not 1 <= max_calls <= 30000:
        raise ValueError("experiment exceeds call budget")
    cases = dataset(seed, count)
    run_id = str(uuid.uuid4())
    config = dict(seed=seed, count=count, policies=policies, provider=provider.name,
                  dataset_sha256=fingerprint(cases), version=__version__,
                  max_calls=max_calls)
    store.create_run(db, run_id, config)
    try:
        for case in cases:
            memory = Memory(case.events)
            for policy in policies:
                start = time.monotonic()
                error = None
                answer = ""
                input_tokens = output_tokens = None
                try:
                    result = provider.answer(case.question, case.subject, case.field,
                                             memory.retrieve(case.subject, case.field, policy))
                    answer = result.text.strip()
                    input_tokens, output_tokens = result.input_tokens, result.output_tokens
                except Exception as exc:
                    # Never persist provider exception messages (may include credentials).
                    error = type(exc).__name__
                store.record(db, run_id, case.id, case.category, policy,
                             error is None and answer == case.expected, answer[:4096],
                             (time.monotonic()-start)*1000, input_tokens, output_tokens, error)
    except BaseException:
        store.finish(db, run_id, "interrupted")
        raise
    store.finish(db, run_id, "complete")
    return run_id

def report(db, run_id):
    run_row = db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
    if not run_row:
        raise ValueError("unknown run")
    config = json.loads(run_row["config"])
    rows = [dict(r) for r in db.execute("SELECT * FROM results WHERE run_id=?", (run_id,))]
    metrics = {}
    for policy in config["policies"]:
        subset = [r for r in rows if r["policy"] == policy]
        n = len(subset)
        categories = {}
        for category in sorted({r["category"] for r in subset}):
            group = [r for r in subset if r["category"] == category]
            categories[category] = sum(r["correct"] for r in group)/len(group)
        metrics[policy] = dict(n=n, accuracy=sum(r["correct"] for r in subset)/n if n else None,
            errors=sum(r["error"] is not None for r in subset),
            median_latency_ms=statistics.median(r["latency_ms"] for r in subset) if n else None,
            input_tokens=sum(r["input_tokens"] or 0 for r in subset) if any(r["input_tokens"] is not None for r in subset) else None,
            output_tokens=sum(r["output_tokens"] or 0 for r in subset) if any(r["output_tokens"] is not None for r in subset) else None,
            by_category=categories)
    comparisons = {}
    if "window" in config["policies"]:
        base = {r["case_id"]: r["correct"] for r in rows if r["policy"] == "window"}
        for policy in config["policies"]:
            if policy == "window":
                continue
            delta = [r["correct"]-base[r["case_id"]] for r in rows
                     if r["policy"] == policy and r["case_id"] in base]
            if delta:
                rng = random.Random(73)
                samples = sorted(statistics.mean(rng.choices(delta,k=len(delta))) for _ in range(1000))
                comparisons[policy] = dict(paired_n=len(delta), delta=statistics.mean(delta),
                                           bootstrap_95=[samples[25], samples[974]])
    return dict(id=run_id, state=run_row["state"], config=config,
                metrics=metrics, paired_vs_window=comparisons)

def validate(db, provider, approval_id, seed, count, max_calls):
    row = db.execute("""SELECT a.policy,r.config FROM approvals a
                      JOIN runs r ON r.id=a.run_id WHERE a.id=?""",
                     (approval_id,)).fetchone()
    if not row:
        raise ValueError("unknown approval")
    config = json.loads(row["config"])
    if seed == config["seed"]:
        raise ValueError("validation seed must differ from development seed")
    if provider.name != config["provider"]:
        raise ValueError("validation provider must match development provider")
    return run(db, provider, seed, count, tuple(dict.fromkeys(("window", row["policy"]))), max_calls)
