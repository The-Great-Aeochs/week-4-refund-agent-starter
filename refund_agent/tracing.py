"""In-memory spans for one run. The workshop can replace the trace destination."""

from contextlib import contextmanager
from dataclasses import dataclass, field
from time import perf_counter
from uuid import uuid4


@dataclass
class Span:
    id: str
    parent_id: str | None
    name: str
    start_ms: float
    duration_ms: float = 0
    status: str = "ok"
    attributes: dict = field(default_factory=dict)


class Trace:
    def __init__(self):
        self.id = uuid4().hex
        self.spans = []
        self._active = []
        self._start = perf_counter()

    @contextmanager
    def span(self, name, **attributes):
        start = perf_counter()
        parent_id = self._active[-1] if self._active else None
        span = Span(uuid4().hex[:16], parent_id, name, round((start - self._start) * 1000, 2))
        span.attributes.update(attributes)
        self.spans.append(span)
        self._active.append(span.id)
        try:
            yield span.attributes
        except Exception as error:
            span.status = "error"
            span.attributes["error_type"] = type(error).__name__
            raise
        finally:
            span.duration_ms = round((perf_counter() - start) * 1000, 2)
            self._active.pop()
