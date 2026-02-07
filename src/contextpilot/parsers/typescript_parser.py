"""TypeScript/JavaScript code parser using regex-based analysis."""

from pathlib import Path
import re
from contextpilot.parsers.base import BaseParser
from contextpilot.graph.models import CodeNode, CodeEdge, NodeType, EdgeType
from contextpilot.graph.weights import WeightCalculator


class TypeScriptParser(BaseParser):
    EXTENSIONS = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
    
    IMPORT_FROM_PATTERN = re.compile(
        r"^import\s+(?:(?:\{[^}]+\}|\*\s+as\s+\w+|\w+)(?:\s*,\s*(?:\{[^}]+\}|\*\s+as\s+\w+|\w+))*\s+from\s+)?['\"]([^'\"]+)['\"]",
        re.MULTILINE,
    )
    REQUIRE_PATTERN = re.compile(
        r"require\s*\(\s*['\"]([^'\"]+)['\"]\s*\)",
    )
    EXPORT_FROM_PATTERN = re.compile(
        r"^export\s+(?:\{[^}]+\}|\*)\s+from\s+['\"]([^'\"]+)['\"]",
        re.MULTILINE,
    )
    CLASS_PATTERN = re.compile(
        r"^(?:export\s+)?(?:abstract\s+)?class\s+(\w+)(?:\s+extends\s+(\w+))?(?:\s+implements\s+([^{]+))?",
        re.MULTILINE,
    )
    FUNCTION_PATTERN = re.compile(
        r"^(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*(?:<[^>]+>)?\s*\(",
        re.MULTILINE,
    )
    ARROW_FUNCTION_PATTERN = re.compile(
        r"^(?:export\s+)?(?:const|let|var)\s+(\w+)\s*(?::\s*[^=]+)?\s*=\s*(?:async\s+)?(?:\([^)]*\)|[^=])\s*=>",
        re.MULTILINE,
    )
    INTERFACE_PATTERN = re.compile(
        r"^(?:export\s+)?interface\s+(\w+)(?:\s+extends\s+([^{]+))?",
        re.MULTILINE,
    )
    TYPE_PATTERN = re.compile(
        r"^(?:export\s+)?type\s+(\w+)\s*(?:<[^>]+>)?\s*=",
        re.MULTILINE,
    )

    def __init__(self, project_root: Path | None = None):
        self.project_root = project_root
        self._file_index: dict[str, str] = {}

    def set_project_root(self, root: Path) -> None:
        self.project_root = root
        self._build_file_index(root)

    def _build_file_index(self, root: Path) -> None:
        self._file_index.clear()
        ignore_dirs = {"node_modules", ".git", "dist", "build", ".next", "coverage", "__pycache__"}
        
        for ext in self.EXTENSIONS:
            for ts_file in root.rglob(f"*{ext}"):
                if any(ign in ts_file.parts for ign in ignore_dirs):
                    continue
                
                try:
                    rel_path = ts_file.relative_to(root)
                except ValueError:
                    continue
                
                module_path = str(rel_path.with_suffix("")).replace("\\", "/")
                self._file_index[module_path] = str(ts_file.resolve())
                
                if module_path.endswith("/index"):
                    dir_path = module_path[:-6]
                    self._file_index[dir_path] = str(ts_file.resolve())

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

        for pattern in [self.IMPORT_FROM_PATTERN, self.REQUIRE_PATTERN, self.EXPORT_FROM_PATTERN]:
            for match in pattern.finditer(content):
                import_path = match.group(1)
                
                if not import_path.startswith(".") and not import_path.startswith("/"):
                    continue
                
                target = self._resolve_import(import_path, file_dir)
                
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

        for match in self.ARROW_FUNCTION_PATTERN.finditer(content):
            func_name = match.group(1)
            if func_name.startswith("_"):
                continue
            line_num = content[:match.start()].count("\n") + 1
            func_content = self._extract_arrow_function(lines, line_num - 1)
            
            nodes.append(CodeNode(
                path=file_id,
                symbol=func_name,
                node_type=NodeType.FUNCTION,
                tokens=self.count_tokens(func_content),
                content=func_content,
                line_start=line_num,
            ))

        for match in self.INTERFACE_PATTERN.finditer(content):
            interface_name = match.group(1)
            line_num = content[:match.start()].count("\n") + 1
            interface_content = self._extract_block(lines, line_num - 1)
            
            nodes.append(CodeNode(
                path=file_id,
                symbol=interface_name,
                node_type=NodeType.CLASS,
                tokens=self.count_tokens(interface_content),
                content=interface_content,
                line_start=line_num,
            ))

        return nodes

    def _resolve_import(self, import_path: str, current_dir: Path) -> str | None:
        if import_path.startswith("./"):
            resolved = current_dir / import_path[2:]
        elif import_path.startswith("../"):
            resolved = (current_dir / import_path).resolve()
        elif import_path.startswith("/") and self.project_root:
            resolved = self.project_root / import_path[1:]
        else:
            return None
        
        extensions = [".ts", ".tsx", ".js", ".jsx", ""]
        for ext in extensions:
            candidate = resolved.with_suffix(ext) if ext else resolved
            if candidate.exists() and candidate.is_file():
                return str(candidate.resolve())
            
            index_candidate = candidate / "index.ts"
            if index_candidate.exists():
                return str(index_candidate.resolve())
            
            index_js = candidate / "index.js"
            if index_js.exists():
                return str(index_js.resolve())
        
        return None

    def _extract_block(self, lines: list[str], start_line: int) -> str:
        if start_line >= len(lines):
            return ""
        
        block_lines = [lines[start_line]]
        brace_count = lines[start_line].count("{") - lines[start_line].count("}")
        
        for line in lines[start_line + 1:]:
            block_lines.append(line)
            brace_count += line.count("{") - line.count("}")
            if brace_count <= 0:
                break
        
        return "\n".join(block_lines)

    def _extract_arrow_function(self, lines: list[str], start_line: int) -> str:
        if start_line >= len(lines):
            return ""
        
        first_line = lines[start_line]
        
        if "=>" in first_line and "{" not in first_line:
            return first_line
        
        return self._extract_block(lines, start_line)
