"""Core data models for code graph representation."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterator


class NodeType(Enum):
    FILE = "file"
    CLASS = "class"
    FUNCTION = "function"
    METHOD = "method"
    VARIABLE = "variable"
    MODULE = "module"


class EdgeType(Enum):
    IMPORTS = "imports"
    CALLS = "calls"
    INHERITS = "inherits"
    IMPLEMENTS = "implements"
    REFERENCES = "references"
    CONTAINS = "contains"


@dataclass(slots=True)
class CodeNode:
    path: str
    symbol: str
    node_type: NodeType
    tokens: int = 0
    content: str = ""
    line_start: int = 0
    line_end: int = 0

    @property
    def id(self) -> str:
        return f"{self.path}::{self.symbol}" if self.symbol else self.path


@dataclass(slots=True)
class CodeEdge:
    source: str
    target: str
    weight: float
    edge_type: EdgeType

    def __hash__(self) -> int:
        return hash((self.source, self.target, self.edge_type))


@dataclass
class CodeGraph:
    nodes: dict[str, CodeNode] = field(default_factory=dict)
    adjacency: dict[str, list[tuple[str, float]]] = field(default_factory=dict)
    reverse_adjacency: dict[str, list[tuple[str, float]]] = field(default_factory=dict)

    def add_node(self, node: CodeNode) -> None:
        self.nodes[node.id] = node
        if node.id not in self.adjacency:
            self.adjacency[node.id] = []
        if node.id not in self.reverse_adjacency:
            self.reverse_adjacency[node.id] = []

    def add_edge(self, edge: CodeEdge) -> None:
        if edge.source not in self.adjacency:
            self.adjacency[edge.source] = []
        self.adjacency[edge.source].append((edge.target, edge.weight))
        
        if edge.target not in self.reverse_adjacency:
            self.reverse_adjacency[edge.target] = []
        self.reverse_adjacency[edge.target].append((edge.source, edge.weight))

    def neighbors(self, node_id: str) -> Iterator[tuple[str, float]]:
        yield from self.adjacency.get(node_id, [])

    def predecessors(self, node_id: str) -> Iterator[tuple[str, float]]:
        yield from self.reverse_adjacency.get(node_id, [])

    @property
    def num_nodes(self) -> int:
        return len(self.nodes)

    @property
    def num_edges(self) -> int:
        return sum(len(edges) for edges in self.adjacency.values())

    def get_node(self, node_id: str) -> CodeNode | None:
        return self.nodes.get(node_id)
