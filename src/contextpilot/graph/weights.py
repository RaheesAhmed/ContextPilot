"""Edge weight calculations for code dependency graph."""

import math
from contextpilot.graph.models import EdgeType


class WeightCalculator:
    BASE_WEIGHTS: dict[EdgeType, float] = {
        EdgeType.IMPORTS: 1.0,
        EdgeType.CALLS: 1.0,
        EdgeType.INHERITS: 0.5,
        EdgeType.IMPLEMENTS: 0.7,
        EdgeType.REFERENCES: 2.0,
        EdgeType.CONTAINS: 0.3,
    }

    SAME_DIRECTORY_BONUS: float = 0.8
    CALL_FREQUENCY_FACTOR: float = 1.0

    @classmethod
    def calculate(
        cls,
        edge_type: EdgeType,
        call_frequency: int = 1,
        same_directory: bool = False,
    ) -> float:
        base = cls.BASE_WEIGHTS.get(edge_type, 1.5)
        
        if edge_type == EdgeType.CALLS and call_frequency > 1:
            base = cls.CALL_FREQUENCY_FACTOR / math.log(call_frequency + 1)
        
        if same_directory:
            base *= cls.SAME_DIRECTORY_BONUS
        
        return max(0.1, base)

    @classmethod
    def normalize_weights(cls, weights: list[float]) -> list[float]:
        if not weights:
            return []
        max_weight = max(weights)
        if max_weight == 0:
            return weights
        return [w / max_weight for w in weights]
