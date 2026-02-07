"""Context explanation generator."""

from pathlib import Path
from contextpilot.context.selector import ContextFile


class ContextExplainer:
    def explain(
        self,
        selected: list[ContextFile],
        entry_points: list[str],
        query: str | None = None,
    ) -> str:
        if not selected:
            return "No files selected. The entry points may not have connected dependencies."

        total_tokens = sum(f.tokens for f in selected)
        
        lines = [
            "## Context Selection Summary",
            "",
            f"**Query**: {query or 'N/A'}",
            f"**Entry Points**: {', '.join(Path(ep).name for ep in entry_points[:3])}",
            f"**Files Selected**: {len(selected)}",
            f"**Total Tokens**: {total_tokens:,}",
            "",
            "### Selected Files",
            "",
            "| File | Tokens | Relevance | Reason |",
            "|------|--------|-----------|--------|",
        ]

        for f in selected:
            reason = self._infer_reason(f, entry_points)
            lines.append(
                f"| {Path(f.path).name} | {f.tokens:,} | {f.relevance_score:.2f} | {reason} |"
            )

        return "\n".join(lines)

    def explain_path(
        self,
        source: str,
        target: str,
        path: list[str],
    ) -> str:
        if not path:
            return f"No path found from {Path(source).name} to {Path(target).name}"

        lines = [
            f"## Path: {Path(source).name} → {Path(target).name}",
            "",
            f"**Hops**: {len(path) - 1}",
            "",
            "### Traversal",
            "",
        ]

        for i, node in enumerate(path):
            prefix = "→ " if i > 0 else "📍 "
            lines.append(f"{prefix}{Path(node).name}")

        return "\n".join(lines)

    def _infer_reason(self, file: ContextFile, entry_points: list[str]) -> str:
        if file.path in entry_points:
            return "Entry point"
        elif file.distance < 1.0:
            return "Direct import"
        elif file.distance < 2.0:
            return "1-hop dependency"
        elif file.distance < 4.0:
            return "Transitive dependency"
        else:
            return "Related code"
