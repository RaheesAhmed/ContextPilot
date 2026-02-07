"""Abstract base parser for code analysis."""

from abc import ABC, abstractmethod
from pathlib import Path
from contextpilot.graph.models import CodeNode, CodeEdge


class BaseParser(ABC):
    EXTENSIONS: tuple[str, ...] = ()

    @abstractmethod
    def parse_file(self, file_path: Path) -> tuple[list[CodeNode], list[CodeEdge]]:
        pass

    @abstractmethod
    def extract_imports(self, content: str, file_path: Path) -> list[CodeEdge]:
        pass

    @abstractmethod
    def extract_symbols(self, content: str, file_path: Path) -> list[CodeNode]:
        pass

    def can_parse(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in self.EXTENSIONS

    @staticmethod
    def count_tokens(content: str) -> int:
        try:
            import tiktoken
            enc = tiktoken.get_encoding("cl100k_base")
            return len(enc.encode(content))
        except Exception:
            return len(content) // 4
