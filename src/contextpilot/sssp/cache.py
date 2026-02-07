"""Path memoization cache for SSSP results."""

from dataclasses import dataclass, field
from typing import Any
import time
import hashlib


@dataclass
class CacheEntry:
    distances: dict[str, float]
    timestamp: float
    graph_hash: str


class PathCache:
    def __init__(self, max_entries: int = 100, ttl_seconds: float = 300.0):
        self.max_entries = max_entries
        self.ttl_seconds = ttl_seconds
        self._cache: dict[str, CacheEntry] = {}
        self._access_order: list[str] = []

    def get(self, source: str, graph_hash: str) -> dict[str, float] | None:
        key = self._make_key(source, graph_hash)
        entry = self._cache.get(key)
        
        if entry is None:
            return None
        
        if time.time() - entry.timestamp > self.ttl_seconds:
            self._remove(key)
            return None
        
        if entry.graph_hash != graph_hash:
            self._remove(key)
            return None
        
        self._access_order.remove(key)
        self._access_order.append(key)
        
        return entry.distances

    def put(self, source: str, graph_hash: str, distances: dict[str, float]) -> None:
        if len(self._cache) >= self.max_entries:
            self._evict_oldest()
        
        key = self._make_key(source, graph_hash)
        self._cache[key] = CacheEntry(
            distances=distances.copy(),
            timestamp=time.time(),
            graph_hash=graph_hash,
        )
        self._access_order.append(key)

    def invalidate(self, graph_hash: str | None = None) -> None:
        if graph_hash is None:
            self._cache.clear()
            self._access_order.clear()
        else:
            keys_to_remove = [
                k for k, v in self._cache.items() if v.graph_hash == graph_hash
            ]
            for key in keys_to_remove:
                self._remove(key)

    def _make_key(self, source: str, graph_hash: str) -> str:
        return f"{graph_hash}::{source}"

    def _remove(self, key: str) -> None:
        if key in self._cache:
            del self._cache[key]
        if key in self._access_order:
            self._access_order.remove(key)

    def _evict_oldest(self) -> None:
        if self._access_order:
            oldest = self._access_order.pop(0)
            self._remove(oldest)

    @staticmethod
    def compute_graph_hash(adjacency: dict[str, Any]) -> str:
        content = str(sorted(adjacency.keys()))
        return hashlib.md5(content.encode()).hexdigest()[:16]
