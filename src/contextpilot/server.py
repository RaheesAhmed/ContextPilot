"""ContextPilot MCP Server - Breakthrough SSSP-based context optimization."""

from pathlib import Path
from mcp.server import FastMCP

from contextpilot.graph.builder import GraphBuilder
from contextpilot.graph.models import CodeGraph
from contextpilot.sssp.hierarchical import HierarchicalSSSP
from contextpilot.context.selector import ContextSelector
from contextpilot.context.explainer import ContextExplainer


mcp = FastMCP(
    "ContextPilot",
    instructions="Breakthrough SSSP-based context optimization for AI agents. "
    "First call index_project to build the code graph, then use get_optimal_context "
    "to find the most relevant files for any query.",
)

_graphs: dict[str, CodeGraph] = {}
_builder = GraphBuilder()
_selector = ContextSelector(HierarchicalSSSP())
_explainer = ContextExplainer()


@mcp.tool()
def index_project(project_path: str) -> dict[str, object]:
    """Build code dependency graph for a project.
    
    Args:
        project_path: Absolute path to the project directory
    
    Returns:
        Statistics about the indexed codebase
    """
    path = Path(project_path).resolve()
    
    if not path.exists():
        return {"error": 1, "message": f"Path does not exist: {path}"}
    
    graph = _builder.build(path)
    _graphs[str(path)] = graph
    
    return {
        "nodes": graph.num_nodes,
        "edges": graph.num_edges,
        "project": str(path),
    }


@mcp.tool()
def get_optimal_context(
    project_path: str,
    entry_files: list[str],
    query: str = "",
    token_budget: int = 8000,
) -> dict[str, object]:
    """Get the most relevant files for a query within token budget.
    
    Uses breakthrough SSSP algorithm for O(m log^(2/3) n) performance.
    
    Args:
        project_path: Path to indexed project
        entry_files: List of entry point file paths
        query: Optional query to boost keyword matches
        token_budget: Maximum tokens to include
    
    Returns:
        Optimal context selection with files and explanations
    """
    path = str(Path(project_path).resolve())
    
    graph = _graphs.get(path)
    if not graph:
        return {"error": 1, "message": "Project not indexed. Call index_project first."}
    
    if query:
        result = _selector.select_for_query(graph, entry_files, query, token_budget)
    else:
        result = _selector.select(graph, entry_files, token_budget)
    
    return {
        "files": [
            {
                "path": f.path,
                "tokens": f.tokens,
                "relevance": round(f.relevance_score, 3),
                "distance": round(f.distance, 2),
            }
            for f in result.files
        ],
        "total_tokens": result.total_tokens,
        "token_budget": token_budget,
        "explanation": result.explanation,
        "context_prompt": result.to_prompt(),
    }


@mcp.tool()
def get_dependency_path(
    project_path: str,
    source_file: str,
    target_file: str,
) -> dict[str, object]:
    """Find shortest path between two code files.
    
    Args:
        project_path: Path to indexed project
        source_file: Starting file path
        target_file: Destination file path
    
    Returns:
        Shortest path and distance between files
    """
    path = str(Path(project_path).resolve())
    
    graph = _graphs.get(path)
    if not graph:
        return {"error": 1, "message": "Project not indexed. Call index_project first."}
    
    sssp = HierarchicalSSSP()
    distances = sssp.shortest_paths(graph.adjacency, source_file)
    
    if target_file not in distances:
        return {
            "found": False,
            "message": f"No path from {source_file} to {target_file}",
        }
    
    return {
        "found": True,
        "source": source_file,
        "target": target_file,
        "distance": round(distances[target_file], 3),
    }


@mcp.tool()
def analyze_change_impact(
    project_path: str,
    file_path: str,
) -> dict[str, object]:
    """Find all files affected by changing a file (blast radius).
    
    Args:
        project_path: Path to indexed project
        file_path: File to analyze impact for
    
    Returns:
        List of affected files and risk assessment
    """
    path = str(Path(project_path).resolve())
    
    graph = _graphs.get(path)
    if not graph:
        return {"error": 1, "message": "Project not indexed. Call index_project first."}
    
    sssp = HierarchicalSSSP()
    distances = sssp.shortest_paths(graph.reverse_adjacency, file_path)
    
    affected = sorted(
        [(f, d) for f, d in distances.items() if f != file_path],
        key=lambda x: x[1],
    )
    
    risk_level = "low"
    if len(affected) > 10:
        risk_level = "medium"
    if len(affected) > 30:
        risk_level = "high"
    
    return {
        "file": file_path,
        "affected_count": len(affected),
        "risk_level": risk_level,
        "affected_files": [
            {"path": f, "distance": round(d, 2)}
            for f, d in affected[:20]
        ],
    }


@mcp.tool()
def get_learning_path(
    project_path: str,
    target_concept: str,
    max_files: int = 10,
) -> dict[str, object]:
    """Get optimal order to understand a concept in the codebase.
    
    Args:
        project_path: Path to indexed project
        target_concept: Keyword or symbol to understand
        max_files: Maximum files in learning path
    
    Returns:
        Ordered list of files to read
    """
    path = str(Path(project_path).resolve())
    
    graph = _graphs.get(path)
    if not graph:
        return {"error": 1, "message": "Project not indexed. Call index_project first."}
    
    target_nodes = [
        node_id for node_id, node in graph.nodes.items()
        if target_concept.lower() in node.symbol.lower()
    ]
    
    if not target_nodes:
        return {"found": False, "message": f"No symbols matching '{target_concept}'"}
    
    result = _selector.select(graph, target_nodes, token_budget=50000, max_files=max_files)
    
    return {
        "concept": target_concept,
        "learning_path": [
            {
                "order": i + 1,
                "path": f.path,
                "tokens": f.tokens,
                "relevance": round(f.relevance_score, 3),
            }
            for i, f in enumerate(result.files)
        ],
    }


@mcp.tool()
def get_graph_stats(project_path: str) -> dict[str, object]:
    """Get codebase graph statistics.
    
    Args:
        project_path: Path to indexed project
    
    Returns:
        Graph statistics including nodes, edges, and density
    """
    path = str(Path(project_path).resolve())
    
    graph = _graphs.get(path)
    if not graph:
        return {"error": 1, "message": "Project not indexed. Call index_project first."}
    
    total_tokens = sum(node.tokens for node in graph.nodes.values())
    
    return {
        "project": path,
        "nodes": graph.num_nodes,
        "edges": graph.num_edges,
        "total_tokens": total_tokens,
        "density": round(graph.num_edges / max(1, graph.num_nodes), 3),
        "indexed": True,
    }


def main():
    mcp.run()


if __name__ == "__main__":
    main()

