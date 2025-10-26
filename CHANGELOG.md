# Changelog

All notable changes to Lugar will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Infrastructure

- Complete project foundation setup
- Python packaging with pyproject.toml
- Database migrations with Alembic
- Comprehensive testing infrastructure
- Quality gates (pre-commit, GitHub Actions)
- MCP server configuration
- Developer tooling (VS Code, Makefile)
- Parallel development workflow with Git worktrees
- 21 custom Claude Code commands

### Documentation

- Complete documentation suite in docs/
- Product Requirements Document (PRD.md)
- Getting started guides
- Architecture documentation
- Development guides
- MCP setup guide
- Parallel development guide
- Contributing guidelines

### Dependencies Added

- aiolimiter==1.1.0 (async rate limiting)
- python-json-logger==2.0.7 (JSON logging)
- colorlog==6.8.0 (colored console logs)
- pytest-mock==3.12.0 (test mocking)
- pytest-timeout==2.2.0 (test timeouts)
- responses==0.25.0 (HTTP mocking)
- factory-boy==3.3.0 (test factories)
- faker==22.0.0 (fake data)
- pre-commit==3.6.0 (git hooks)
- types-pytz, types-python-dateutil (type stubs)

### Dependencies Updated

- playwright: 1.41.0 → 1.42.0

### Dependencies Removed

- requests==2.31.0 (replaced by httpx)

## [0.1.0] - 2025-01-26

### Added

- Initial project structure
- Docker development environment
- Configuration management system
- Comprehensive documentation

### Infrastructure

- PostgreSQL database setup
- FastAPI application skeleton
- Telegram bot skeleton
- Scraper framework
- Docker Compose configuration

### Documentation

- README.md
- CLAUDE.md (Claude Code instructions)
- PRD.md (Product Requirements)
- Complete docs/ directory structure

[Unreleased]: https://github.com/jpoindexter/lugar/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/jpoindexter/lugar/releases/tag/v0.1.0
