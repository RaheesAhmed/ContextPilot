# ContextPilot

> 🚀 Breakthrough SSSP-based context optimization MCP server for AI agents

## What is ContextPilot?

ContextPilot solves the **AI context problem** using the 2025 breakthrough shortest-paths algorithm. Instead of sending random files or using slow embedding search, ContextPilot finds the **optimal context** for any query.

### Key Features

- **Breakthrough Algorithm**: O(m log²/³ n) - First improvement over Dijkstra in 66 years
- **Token-Aware**: Respects your context window budget
- **MCP Server**: Works with Claude, Cursor, and any MCP client
- **Multi-Language**: Supports **Python** and **TypeScript/JavaScript** codebases


## Usage

### Run as MCP Server

```bash
uv run contextpilot
```

## Contributing

We love contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for details.

---

## Integration with AI Tools

### Cursor

Add to `.cursor/mcp.json` in your project root:

```json
{
  "mcpServers": {
    "contextpilot": {
      "command": "uv",
      "args": ["run", "--directory", "D:/whatsly/contextpilot", "contextpilot"]
    }
  }
}
```

Restart Cursor. ContextPilot tools will appear in the MCP tools panel.

---

### Claude Desktop

Add to `%APPDATA%\Claude\claude_desktop_config.json` (Windows) or `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS):

```json
{
  "mcpServers": {
    "contextpilot": {
      "command": "uv",
      "args": ["run", "--directory", "D:/whatsly/contextpilot", "contextpilot"]
    }
  }
}
```

Or use the CLI:
```bash
uv run mcp install src/contextpilot/server.py --name "ContextPilot"
```

---

### Windsurf

Add to `.windsurf/mcp.json`:

```json
{
  "mcpServers": {
    "contextpilot": {
      "command": "uv",
      "args": ["run", "--directory", "D:/whatsly/contextpilot", "contextpilot"]
    }
  }
}
```

---

### Cline (VS Code)

1. Open VS Code settings
2. Search for "Cline MCP"
3. Add server configuration:

```json
{
  "contextpilot": {
    "command": "uv",
    "args": ["run", "--directory", "D:/whatsly/contextpilot", "contextpilot"]
  }
}
```

---

### Zed

Add to `~/.config/zed/settings.json`:

```json
{
  "context_servers": {
    "contextpilot": {
      "command": {
        "path": "uv",
        "args": ["run", "--directory", "D:/whatsly/contextpilot", "contextpilot"]
      }
    }
  }
}
```

---

## MCP Tools

| Tool | Description |
|------|-------------|
| `index_project` | Build code dependency graph for a project |
| `get_optimal_context` | Find best files for a query within token budget |
| `get_dependency_path` | Shortest path between two symbols |
| `analyze_change_impact` | Blast radius for code changes |
| `get_learning_path` | Optimal order to understand a concept |
| `get_graph_stats` | Codebase analytics |

## Algorithm

Based on the 2025 paper "Breaking the Sorting Barrier for Directed Single-Source Shortest Paths" by Duan et al.

## License

MIT

