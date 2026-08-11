# Domain Documentation

The domain language and architectural history are stored at the repo root and in a centralized `docs/` folder.

## Components

- **`CONTEXT.md`**: (At root) The source of truth for domain terms, core concepts, and the project's "Why".
- **`docs/adr/`**: Architectural Decision Records. Markdown files tracking significant technical choices.

## Rules for Agents

- Always read `CONTEXT.md` before proposing major architectural changes.
- Consult `docs/adr/` when diagnosing bugs that might be rooted in past design decisions.
- When making a significant new architectural choice, create a new ADR.
