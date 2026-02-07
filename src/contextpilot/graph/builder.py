"""Graph builder from codebase directory."""

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from contextpilot.graph.models import CodeGraph, CodeNode, CodeEdge
from contextpilot.parsers.base import BaseParser
from contextpilot.parsers.python_parser import PythonParser
from contextpilot.parsers.typescript_parser import TypeScriptParser


class GraphBuilder:
    DEFAULT_IGNORE = {
        "__pycache__",
        ".git",
        ".venv",
        "venv",
        "node_modules",
        ".mypy_cache",
        ".pytest_cache",
        "dist",
        "build",
        ".egg-info",
    }

    def __init__(self, parsers: list[BaseParser] | None = None):
        self.parsers = parsers or [PythonParser(), TypeScriptParser()]
        self._extension_map: dict[str, BaseParser] = {}
        for parser in self.parsers:
            for ext in parser.EXTENSIONS:
                self._extension_map[ext] = parser

    def build(
        self,
        root_path: str | Path,
        max_workers: int = 4,
        ignore_dirs: set[str] | None = None,
    ) -> CodeGraph:
        root = Path(root_path).resolve()
        ignore = ignore_dirs or self.DEFAULT_IGNORE
        
        for parser in self.parsers:
            if hasattr(parser, "set_project_root"):
                parser.set_project_root(root)
        
        files = self._collect_files(root, ignore)
        graph = CodeGraph()
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            results = list(executor.map(self._parse_file, files))
        
        for nodes, edges in results:
            for node in nodes:
                graph.add_node(node)
            for edge in edges:
                graph.add_edge(edge)
        
        return graph

    def build_incremental(
        self,
        graph: CodeGraph,
        changed_files: list[Path],
    ) -> CodeGraph:
        for file_path in changed_files:
            file_id = str(file_path)
            if file_id in graph.nodes:
                del graph.nodes[file_id]
                graph.adjacency.pop(file_id, None)
            
            nodes, edges = self._parse_file(file_path)
            for node in nodes:
                graph.add_node(node)
            for edge in edges:
                graph.add_edge(edge)
        
        return graph

    def _collect_files(self, root: Path, ignore: set[str]) -> list[Path]:
        files = []
        for item in root.rglob("*"):
            if item.is_file() and not any(ign in item.parts for ign in ignore):
                if item.suffix.lower() in self._extension_map:
                    files.append(item)
        return files

    def _parse_file(self, file_path: Path) -> tuple[list[CodeNode], list[CodeEdge]]:
        parser = self._extension_map.get(file_path.suffix.lower())
        if parser is None:
            return [], []
        return parser.parse_file(file_path)
