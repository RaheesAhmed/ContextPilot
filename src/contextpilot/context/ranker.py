"""Multi-signal context ranking."""

from dataclasses import dataclass
from contextpilot.graph.models import CodeGraph


@dataclass
class RankingSignals:
    distance_score: float = 0.0
    keyword_score: float = 0.0
    recency_score: float = 0.0
    size_penalty: float = 0.0
    
    @property
    def combined(self) -> float:
        return (
            self.distance_score * 0.5 +
            self.keyword_score * 0.3 +
            self.recency_score * 0.15 -
            self.size_penalty * 0.05
        )


class ContextRanker:
    def __init__(
        self,
        distance_weight: float = 0.5,
        keyword_weight: float = 0.3,
        recency_weight: float = 0.15,
        size_penalty_weight: float = 0.05,
    ):
        self.distance_weight = distance_weight
        self.keyword_weight = keyword_weight
        self.recency_weight = recency_weight
        self.size_penalty_weight = size_penalty_weight

    def rank(
        self,
        graph: CodeGraph,
        distances: dict[str, float],
        keywords: list[str],
        edit_times: dict[str, float] | None = None,
    ) -> list[tuple[str, float]]:
        scores: list[tuple[str, float]] = []
        
        max_dist = max(distances.values()) if distances else 1.0
        current_time = 0.0
        
        if edit_times:
            current_time = max(edit_times.values())

        for node_id, dist in distances.items():
            node = graph.get_node(node_id)
            if not node:
                continue

            signals = RankingSignals()
            
            signals.distance_score = 1.0 - (dist / max_dist) if max_dist > 0 else 1.0
            
            if keywords:
                matches = sum(1 for kw in keywords if kw in node.symbol.lower() or kw in node.content.lower())
                signals.keyword_score = min(1.0, matches / len(keywords))
            
            if edit_times and node_id in edit_times:
                time_diff = current_time - edit_times[node_id]
                signals.recency_score = 1.0 / (1.0 + time_diff / 86400)
            
            if node.tokens > 2000:
                signals.size_penalty = min(1.0, (node.tokens - 2000) / 8000)

            scores.append((node_id, signals.combined))

        scores.sort(key=lambda x: x[1], reverse=True)
        return scores
