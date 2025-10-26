#!/usr/bin/env python3
"""
Check that files are organized in the correct directories.

Project structure rules (from CLAUDE.md and analysis):
- Scrapers → src/scrapers/
- AI agents → src/ai/
- Telegram bot → src/telegram/
- Tests → tests/
- Migrations → migrations/
- Config files → config/ (JSON/YAML/TOML only, no .py)
- Documentation → docs/ (Markdown only)
"""

import sys
from pathlib import Path
from typing import Dict, List, Tuple

# Directory organization rules
ORGANIZATION_RULES: Dict[str, List[str]] = {
    # Pattern: expected_directory
    "*_scraper.py": ["src/scrapers"],
    "scraper_*.py": ["src/scrapers"],
    "*Agent*.py": ["src/ai"],
    "*agent*.py": ["src/ai"],
    "filter.py": ["src/ai"],
    "analyzer.py": ["src/ai"],
    "test_*.py": ["tests"],
    "*_test.py": ["tests"],
    "conftest.py": ["tests"],
}

# Files that must be in specific locations
REQUIRED_LOCATIONS: Dict[str, str] = {
    "main.py": "src",
    "config.py": "src",
    "database.py": "src",
    "bot.py": "src/telegram",
    "commands.py": "src/telegram",
}


def check_file_location(filepath: Path) -> Tuple[bool, str]:
    """
    Check if a file is in the correct directory.

    Returns:
        (is_valid, expected_location_or_empty)
    """
    filename = filepath.name
    parts = filepath.parts

    # Skip if in migrations (auto-generated)
    if "migrations" in parts and "versions" in parts:
        return True, ""

    # Skip if root-level config files
    root_configs = ["setup.py", "pyproject.toml", "__init__.py"]
    if filename in root_configs and len(parts) == 1:
        return True, ""

    # Check required locations
    if filename in REQUIRED_LOCATIONS:
        expected = REQUIRED_LOCATIONS[filename]
        actual_dir = str(filepath.parent)
        if not actual_dir.endswith(expected.replace("/", "/")):
            return False, expected
        return True, ""

    # Check organization rules by pattern
    for pattern, expected_dirs in ORGANIZATION_RULES.items():
        # Simple pattern matching (startswith/endswith/contains)
        if pattern.startswith("*") and pattern.endswith("*"):
            # Contains pattern
            if pattern[1:-1] in filename:
                actual_dir = str(filepath.parent)
                if not any(expected in actual_dir for expected in expected_dirs):
                    return False, " or ".join(expected_dirs)
        elif pattern.startswith("*"):
            # Endswith pattern
            if filename.endswith(pattern[1:]):
                actual_dir = str(filepath.parent)
                if not any(expected in actual_dir for expected in expected_dirs):
                    return False, " or ".join(expected_dirs)
        elif pattern.endswith("*"):
            # Startswith pattern
            if filename.startswith(pattern[:-1]):
                actual_dir = str(filepath.parent)
                if not any(expected in actual_dir for expected in expected_dirs):
                    return False, " or ".join(expected_dirs)
        else:
            # Exact match
            if filename == pattern:
                actual_dir = str(filepath.parent)
                if not any(expected in actual_dir for expected in expected_dirs):
                    return False, " or ".join(expected_dirs)

    return True, ""


def main() -> int:
    """Check all Python files in the project."""
    # Find all Python files
    root = Path(".")
    python_files = list(root.rglob("*.py"))

    # Exclude patterns
    exclude_patterns = [
        ".venv",
        "venv",
        "build",
        "dist",
        ".git",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".trees",
    ]

    # Filter out excluded files
    python_files = [
        f
        for f in python_files
        if not any(pattern in str(f) for pattern in exclude_patterns)
    ]

    failures: List[Tuple[Path, str]] = []

    for filepath in python_files:
        is_valid, expected = check_file_location(filepath)
        if not is_valid:
            failures.append((filepath, expected))

    if failures:
        print("\n❌ File organization check failed! Files in wrong directories:\n")
        print(f"{'File':<50} {'Expected Location':<30}")
        print("=" * 80)

        for filepath, expected in failures:
            print(f"{str(filepath):<50} {expected:<30}")

        print(f"\n{len(failures)} file(s) in wrong locations.")
        print("\nTo fix:")
        print("  1. Move scrapers to src/scrapers/")
        print("  2. Move AI agents to src/ai/")
        print("  3. Move tests to tests/ with test_ prefix")
        print("  4. Move Telegram code to src/telegram/")
        print("\nFor structure guide, see: docs/02-architecture/")
        return 1

    print("✅ All files are properly organized")
    return 0


if __name__ == "__main__":
    sys.exit(main())
