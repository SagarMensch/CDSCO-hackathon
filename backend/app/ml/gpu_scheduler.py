import threading
import time
from enum import Enum
from dataclasses import dataclass


class GPUResource(str, Enum):
    LLM = "llm"
    EMBEDDING = "embedding"
    RERANKER = "reranker"
    NER = "ner"


@dataclass
class GPUAllocation:
    resource: GPUResource
    acquired_at: float
    released_at: float | None = None


class GPUScheduler:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._current_allocation: GPUAllocation | None = None
            cls._instance._wait_queue: list[tuple[GPUResource, threading.Event]] = []
        return cls._instance

    def acquire(self, resource: GPUResource, timeout: float = 300.0) -> bool:
        event = threading.Event()
        with self._lock:
            if self._current_allocation is None:
                self._current_allocation = GPUAllocation(resource=resource, acquired_at=time.time())
                return True
            self._wait_queue.append((resource, event))

        return event.wait(timeout=timeout)

    def release(self, resource: GPUResource) -> None:
        with self._lock:
            if self._current_allocation and self._current_allocation.resource == resource:
                self._current_allocation.released_at = time.time()
                self._current_allocation = None

                while self._wait_queue:
                    next_resource, next_event = self._wait_queue.pop(0)
                    self._current_allocation = GPUAllocation(
                        resource=next_resource, acquired_at=time.time()
                    )
                    next_event.set()
                    break

    @property
    def current_resource(self) -> GPUResource | None:
        if self._current_allocation:
            return self._current_allocation.resource
        return None
