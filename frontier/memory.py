"""Versioned entity/attribute index; retrieval policies are explicit ablations."""
from .tasks import Event

POLICIES = ("window", "history", "verified")

class Memory:
    def __init__(self, events: tuple[Event, ...]):
        self.events = tuple(sorted(events, key=lambda e: e.sequence))
        self.index: dict[tuple[str, str], list[Event]] = {}
        for event in self.events:
            self.index.setdefault((event.subject, event.field), []).append(event)

    def retrieve(self, subject: str, field: str, policy: str) -> tuple[Event, ...]:
        if policy == "window":
            return self.events[-5:]
        if policy == "history":
            return tuple(self.index.get((subject, field), ()))
        if policy == "verified":
            return tuple(e for e in self.index.get((subject, field), ()) if e.trusted)[-1:]
        raise ValueError("unknown policy")
