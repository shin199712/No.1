# CLAUDE.md

This file provides guidance for AI assistants (Claude and others) working in this repository.

## Repository Overview

**Status**: Newly initialized repository, ready for development.

- **Remote**: `http://local_proxy@127.0.0.1:45103/git/shin199712/No.1`
- **Default branch**: `main` (or `master`)
- **Feature branches**: Follow the `claude/<description>-<session-id>` naming convention

## Git Workflow

### Branch Naming

- Feature branches created by Claude agents follow the pattern:
  `claude/<short-description>-<session-id>`
- Human feature branches: `feature/<description>`, `fix/<description>`, `chore/<description>`

### Commit Conventions

Write clear, concise commit messages in the imperative mood:

```
Add user authentication module
Fix null pointer in payment processor
Refactor API response serialization
```

Avoid vague messages like "fix bug" or "update stuff".

### Push Procedure

Always use:

```bash
git push -u origin <branch-name>
```

If the push fails due to network errors, retry with exponential backoff (2s, 4s, 8s, 16s — up to 4 retries).

### Pull / Fetch

Prefer fetching specific branches:

```bash
git fetch origin <branch-name>
git pull origin <branch-name>
```

## Development Conventions

> **Note**: This repository has no source code yet. When the stack is established, update this section with language-specific conventions, build commands, test commands, and linting setup.

### General Principles

- Keep changes minimal and focused — only modify what is directly required.
- Do not refactor surrounding code while fixing a bug.
- Do not add docstrings, comments, or type annotations to code you didn't touch.
- Prefer editing existing files over creating new ones.
- Avoid backwards-compatibility shims, feature flags, or re-exports for removed code.

### Security

- Never commit secrets, credentials, `.env` files, or API keys.
- Validate input at system boundaries (user input, external APIs). Trust internal code.
- Avoid introducing OWASP Top 10 vulnerabilities (SQL injection, XSS, command injection, etc.).

### File Organization

Document file layout here once the project structure is established. Example placeholder:

```
/
├── src/          # Application source code
├── tests/        # Test suites
├── docs/         # Documentation
└── CLAUDE.md     # This file
```

## Building & Running

> Fill in once build tooling is chosen.

```bash
# Example (update for actual stack)
# npm install && npm run build
# pip install -r requirements.txt
# cargo build
```

## Testing

> Fill in once a test framework is selected.

```bash
# Example (update for actual stack)
# npm test
# pytest
# cargo test
# go test ./...
```

## Linting & Formatting

> Fill in once linting tools are configured.

```bash
# Example (update for actual stack)
# npm run lint
# ruff check . && black .
# cargo clippy
```

## Environment Variables

Document required environment variables here as they are introduced. Example:

| Variable        | Required | Description                  |
|-----------------|----------|------------------------------|
| `DATABASE_URL`  | Yes      | Connection string for the DB |
| `API_KEY`       | Yes      | External service API key     |
| `LOG_LEVEL`     | No       | Logging verbosity (default: `info`) |

Store secrets in `.env` (never committed) and reference `.env.example` for the expected shape.

## AI Assistant Guidelines

When working in this repository as an AI agent:

1. **Read before editing** — always read the target file before making changes.
2. **Stay in scope** — only modify what was explicitly requested.
3. **Prefer the right tool** — use `Read`, `Edit`, `Write`, `Grep`, `Glob` over shell equivalents.
4. **Confirm destructive actions** — force pushes, file deletions, and branch resets require explicit user confirmation.
5. **No silent assumptions** — if requirements are ambiguous, ask before implementing.
6. **One task at a time** — mark todos in progress before starting, complete before moving on.
7. **Push to the correct branch** — the branch name must start with `claude/` and match the session id; pushes to wrong branches return HTTP 403.

## Updating This File

Keep CLAUDE.md current as the project evolves:

- Add the tech stack section when dependencies are chosen.
- Add build, test, and lint commands once tooling is set up.
- Document new environment variables as they are introduced.
- Capture architectural decisions and key conventions here so future AI sessions have accurate context.
