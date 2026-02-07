"""Python code parser using regex-based analysis."""

from pathlib import Path
import re
from contextpilot.parsers.base import BaseParser
from contextpilot.graph.models import CodeNode, CodeEdge, NodeType, EdgeType
from contextpilot.graph.weights import WeightCalculator


class PythonParser(BaseParser):
    EXTENSIONS = (".py",)
    
    IMPORT_FROM_PATTERN = re.compile(
        r"^from\s+([\w.]+)\s+import\s+(.+?)$",
        re.MULTILINE,
    )
    IMPORT_PATTERN = re.compile(
        r"^import\s+([\w.]+)(?:\s+as\s+\w+)?$",
        re.MULTILINE,
    )
    CLASS_PATTERN = re.compile(
        r"^class\s+(\w+)(?:\s*\(([^)]*)\))?:",
        re.MULTILINE,
    )
    FUNCTION_PATTERN = re.compile(
        r"^(?:async\s+)?def\s+(\w+)\s*\(",
        re.MULTILINE,
    )
    CALL_PATTERN = re.compile(r"(\w+)\s*\(")

    def __init__(self, project_root: Path | None = None):
        self.project_root = project_root
        self._file_index: dict[str, str] = {}

    def set_project_root(self, root: Path) -> None:
        self.project_root = root
        self._build_file_index(root)

    def _build_file_index(self, root: Path) -> None:
        self._file_index.clear()
        ignore_dirs = {".venv", "venv", "__pycache__", ".git", "node_modules", ".mypy_cache", "dist", "build"}
        
        src_dir = root / "src"
        search_root = src_dir if src_dir.exists() else root
        
        for py_file in search_root.rglob("*.py"):
            if any(ign in py_file.parts for ign in ignore_dirs):
                continue
            
            try:
                rel_path = py_file.relative_to(search_root)
            except ValueError:
                continue
            
            module_path = str(rel_path.with_suffix("")).replace("\\", ".").replace("/", ".")
            if module_path.endswith(".__init__"):
                module_path = module_path[:-9]
            
            self._file_index[module_path] = str(py_file.resolve())

    def parse_file(self, file_path: Path) -> tuple[list[CodeNode], list[CodeEdge]]:
        try:
            content = file_path.read_text(encoding="utf-8")
        except Exception:
            return [], []

        nodes = self.extract_symbols(content, file_path)
        edges = self.extract_imports(content, file_path)
        
        file_node = CodeNode(
            path=str(file_path),
            symbol="",
            node_type=NodeType.FILE,
            tokens=self.count_tokens(content),
            content=content,
        )
        nodes.insert(0, file_node)
        
        return nodes, edges

    def extract_imports(self, content: str, file_path: Path) -> list[CodeEdge]:
        edges = []
        file_id = str(file_path)
        file_dir = file_path.parent

        for match in self.IMPORT_FROM_PATTERN.finditer(content):
            from_module = match.group(1)
            target = self._resolve_module(from_module, file_dir)
            
            if target:
                same_dir = file_dir == Path(target).parent
                edges.append(CodeEdge(
                    source=file_id,
                    target=target,
                    weight=WeightCalculator.calculate(EdgeType.IMPORTS, same_directory=same_dir),
                    edge_type=EdgeType.IMPORTS,
                ))

        for match in self.IMPORT_PATTERN.finditer(content):
            module = match.group(1)
            target = self._resolve_module(module, file_dir)
            
            if target:
                same_dir = file_dir == Path(target).parent
                edges.append(CodeEdge(
                    source=file_id,
                    target=target,
                    weight=WeightCalculator.calculate(EdgeType.IMPORTS, same_directory=same_dir),
                    edge_type=EdgeType.IMPORTS,
                ))

        return edges

    def extract_symbols(self, content: str, file_path: Path) -> list[CodeNode]:
        nodes = []
        file_id = str(file_path)
        lines = content.split("\n")

        for match in self.CLASS_PATTERN.finditer(content):
            class_name = match.group(1)
            line_num = content[:match.start()].count("\n") + 1
            class_content = self._extract_block(lines, line_num - 1)
            
            nodes.append(CodeNode(
                path=file_id,
                symbol=class_name,
                node_type=NodeType.CLASS,
                tokens=self.count_tokens(class_content),
                content=class_content,
                line_start=line_num,
            ))

        for match in self.FUNCTION_PATTERN.finditer(content):
            func_name = match.group(1)
            if func_name.startswith("_") and not func_name.startswith("__"):
                continue
                
            line_num = content[:match.start()].count("\n") + 1
            func_content = self._extract_block(lines, line_num - 1)
            
            nodes.append(CodeNode(
                path=file_id,
                symbol=func_name,
                node_type=NodeType.FUNCTION,
                tokens=self.count_tokens(func_content),
                content=func_content,
                line_start=line_num,
            ))

        return nodes

    def extract_calls(self, content: str, file_path: Path) -> dict[str, int]:
        call_counts: dict[str, int] = {}
        for match in self.CALL_PATTERN.finditer(content):
            func_name = match.group(1)
            if not func_name[0].isupper() and func_name not in ("if", "for", "while", "with", "return"):
                call_counts[func_name] = call_counts.get(func_name, 0) + 1
        return call_counts

    def _resolve_module(self, module_path: str, current_dir: Path) -> str | None:
        if module_path in self._file_index:
            return self._file_index[module_path]
        
        parts = module_path.split(".")
        for i in range(len(parts), 0, -1):
            partial = ".".join(parts[:i])
            if partial in self._file_index:
                return self._file_index[partial]
        
        if self.project_root:
            module_file = self.project_root / module_path.replace(".", "/")
            candidates = [
                module_file.with_suffix(".py"),
                module_file / "__init__.py",
            ]
            for candidate in candidates:
                if candidate.exists():
                    return str(candidate.resolve())
        
        local_path = current_dir / f"{module_path.replace('.', '/')}.py"
        if local_path.exists():
            return str(local_path.resolve())
        
        return None

    def _extract_block(self, lines: list[str], start_line: int) -> str:
        if start_line >= len(lines):
            return ""
        
        first_line = lines[start_line]
        indent = len(first_line) - len(first_line.lstrip())
        
        block_lines = [first_line]
        for line in lines[start_line + 1:]:
            if line.strip() == "":
                block_lines.append(line)
                continue
            
            current_indent = len(line) - len(line.lstrip())
            if current_indent <= indent and line.strip():
                break
            block_lines.append(line)
        
        return "\n".join(block_lines)
