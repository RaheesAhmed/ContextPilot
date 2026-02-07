"""Context selection using SSSP-based relevance."""

from dataclasses import dataclass, field
from pathlib import Path
from contextpilot.graph.models import CodeGraph, CodeNode
from contextpilot.sssp.hierarchical import HierarchicalSSSP
from contextpilot.sssp.cache import PathCache


@dataclass
class ContextFile:
    path: str
    content: str
    tokens: int
    distance: float
    relevance_score: float


@dataclass
class ContextResult:
    files: list[ContextFile] = field(default_factory=list)
    total_tokens: int = 0
    token_budget: int = 0
    explanation: str = ""

    def to_prompt(self) -> str:
        parts = []
        for f in self.files:
            lang = "python" if f.path.endswith(".py") else "text"
            parts.append(f"### {Path(f.path).name} (relevance: {f.relevance_score:.2f})")
            parts.append(f"```{lang}\n{f.content}\n```")
        return "\n\n".join(parts)


class ContextSelector:
    def __init__(self, sssp_engine: HierarchicalSSSP | None = None):
        self.sssp = sssp_engine or HierarchicalSSSP()
        self.cache = PathCache()

    def select(
        self,
        graph: CodeGraph,
        entry_points: list[str],
        token_budget: int = 8000,
        max_files: int = 20,
    ) -> ContextResult:
        if not entry_points:
            return ContextResult(token_budget=token_budget)

        graph_hash = PathCache.compute_graph_hash(graph.adjacency)
        
        distances = self.sssp.shortest_paths_multi_source(
            graph.adjacency,
            [ep for ep in entry_points if ep in graph.nodes],
        )

        ranked = self._rank_by_distance(graph, distances)
        selected = self._select_within_budget(ranked, token_budget, max_files)

        return ContextResult(
            files=selected,
            total_tokens=sum(f.tokens for f in selected),
            token_budget=token_budget,
            explanation=self._generate_explanation(selected, entry_points),
        )

    def select_for_query(
        self,
        graph: CodeGraph,
        entry_points: list[str],
        query: str,
        token_budget: int = 8000,
    ) -> ContextResult:
        keywords = self._extract_keywords(query)
        boosted_nodes = self._find_keyword_matches(graph, keywords)
        
        all_sources = list(set(entry_points + boosted_nodes))
        
        return self.select(graph, all_sources, token_budget)

    def _rank_by_distance(
        self,
        graph: CodeGraph,
        distances: dict[str, float],
    ) -> list[tuple[CodeNode, float]]:
        ranked = []
        for node_id, dist in distances.items():
            node = graph.get_node(node_id)
            if node and node.content:
                relevance = 1.0 / (1.0 + dist)
                ranked.append((node, relevance))
        
        ranked.sort(key=lambda x: x[1], reverse=True)
        return ranked

    def _select_within_budget(
        self,
        ranked: list[tuple[CodeNode, float]],
        token_budget: int,
        max_files: int,
    ) -> list[ContextFile]:
        selected = []
        current_tokens = 0
        seen_paths: set[str] = set()

        for node, relevance in ranked:
            if len(selected) >= max_files:
                break
            
            if node.path in seen_paths:
                continue
            
            if current_tokens + node.tokens > token_budget:
                continue

            seen_paths.add(node.path)
            current_tokens += node.tokens
            
            selected.append(ContextFile(
                path=node.path,
                content=node.content,
                tokens=node.tokens,
                distance=1.0 / relevance - 1.0 if relevance > 0 else float("inf"),
                relevance_score=relevance,
            ))

        return selected

    def _extract_keywords(self, query: str) -> list[str]:
        stopwords = {"the", "a", "an", "is", "are", "in", "on", "for", "to", "with", "how", "what", "why"}
        words = query.lower().split()
        return [w for w in words if w not in stopwords and len(w) > 2]

    def _find_keyword_matches(self, graph: CodeGraph, keywords: list[str]) -> list[str]:
        matches = []
        for node_id, node in graph.nodes.items():
            score = sum(1 for kw in keywords if kw in node.symbol.lower())
            if score > 0:
                matches.append((node_id, score))
        
        matches.sort(key=lambda x: x[1], reverse=True)
        return [m[0] for m in matches[:10]]

    def _generate_explanation(
        self,
        selected: list[ContextFile],
        entry_points: list[str],
    ) -> str:
        if not selected:
            return "No relevant files found."
        
        lines = [f"Selected {len(selected)} files from entry points:"]
        for ep in entry_points[:3]:
            lines.append(f"  - {Path(ep).name}")
        
        lines.append("\nFiles by relevance:")
        for f in selected[:5]:
            lines.append(f"  - {Path(f.path).name}: {f.relevance_score:.2f}")
        
        return "\n".join(lines)
