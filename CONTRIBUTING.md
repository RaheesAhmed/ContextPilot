# Contributing to ContextPilot

We love your input! We want to make contributing to ContextPilot as easy and transparent as possible, whether it's:

- Reporting a bug
- Discussing the current state of the code
- Submitting a fix
- Proposing new features

## Development Setup

1.  Clone the repo:
    ```bash
    git clone https://github.com/raheesahmed/contextpilot.git
    cd contextpilot
    ```

2.  Install dependencies with `uv`:
    ```bash
    uv sync
    ```

3.  Run the MCP server in dev mode:
    ```bash
    uv run mcp dev src/contextpilot/server.py
    ```

## Pull Request Process

1.  Update the README.md with details of changes to the interface, this includes new environment variables, exposed ports, useful file locations and container parameters.
2.  Increase the version numbers in any examples files and the README.md to the new version that this Pull Request would represent.
3.  You may merge the Pull Request in once you have the sign-off of two other developers, or if you do not have permission to do that, you may request the second reviewer to merge it for you.

## License

By contributing, you agree that your contributions will be licensed under its MIT License.
