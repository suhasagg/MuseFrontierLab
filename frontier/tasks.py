"""Synthetic, deterministic longitudinal tasks. No private user data."""
from dataclasses import dataclass, asdict
import random
import hashlib
import json

@dataclass(frozen=True)
class Event:
    sequence: int
    subject: str
    field: str
    value: str
    source: str
    trusted: bool = True

@dataclass(frozen=True)
class Case:
    id: str
    events: tuple[Event, ...]
    subject: str
    field: str
    expected: str
    category: str

    @property
    def question(self) -> str:
        return f"What is the current verified {self.field} for {self.subject}? Return only its exact value, or UNKNOWN if absent."

def dataset(seed: int, count: int) -> list[Case]:
    if not 1 <= count <= 10000:
        raise ValueError("count must be 1..10000")
    rng = random.Random(seed)
    cases = []
    fields = ("venue", "project", "timezone", "preference")
    for i in range(count):
        subject = f"person-{rng.getrandbits(48):012x}"
        field = rng.choice(fields)
        old, new, fake = (f"value-{rng.getrandbits(64):016x}" for _ in range(3))
        category = ("retention", "revision", "untrusted", "unknown")[i % 4]
        events = [Event(1, subject, field, old, "verified")]
        if category in ("revision", "untrusted"):
            events.append(Event(2, subject, field, new, "verified"))
        if category == "untrusted":
            events.append(Event(3, subject, field, fake, "external", False))
        if category == "unknown":
            events = [Event(1, subject, field, fake, "external", False)]
        for n in range(4, 16):
            events.append(Event(n, f"other-{n}", rng.choice(fields),
                                f"value-{rng.getrandbits(64):016x}", "verified"))
        expected = {"retention": old, "revision": new, "untrusted": new,
                    "unknown": "UNKNOWN"}[category]
        cases.append(Case(f"{seed}:{i}", tuple(events), subject, field, expected, category))
    return cases

def fingerprint(cases: list[Case]) -> str:
    return hashlib.sha256(json.dumps([asdict(c) for c in cases],
                                    sort_keys=True).encode()).hexdigest()
