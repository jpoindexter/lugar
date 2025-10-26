#!/usr/bin/env python3
"""
Check that Python files don't exceed line count limits.

Industry standards and project-specific limits:
- Application code: 300 lines max (stated in CLAUDE.md)
- __init__.py: 50 lines max (imports only)
- Tests: 600 lines max (can be larger due to fixtures)
- conftest.py: Excluded (can be large)
- Migrations: Excluded (auto-generated)
"""

import sys
from pathlib import Path
from typing import Dict, List, Tuple

# Line count limits by pattern
LINE_LIMITS: Dict[str, int] = {
    "src/__init__.py": 50,
    "src/**/__init__.py": 50,
    "src/**/*.py": 300,
    "tests/__init__.py": 50,
    "tests/**/*.py": 600,
}


def count_lines(filepath: Path) -> int:
    """Count non-empty, non-comment lines in a file."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except (UnicodeDecodeError, FileNotFoundError):
        return 0

    # Count all lines (including comments for simplicity)
    # This matches the 300-line limit stated in CLAUDE.md
    return len(lines)


def get_limit_for_file(filepath: Path) -> int:
    """Get the line limit for a specific file."""
    # Check __init__.py first (most restrictive)
    if filepath.name == "__init__.py":
        return 50

    # Check if it's in tests/
    if "tests" in filepath.parts:
        return 600

    # Default for source files
    return 300


def check_file(filepath: str) -> Tuple[bool, int, int]:
    """
    Check if file exceeds line limit.

    Returns:
        (passes, line_count, limit)
    """
    path = Path(filepath)
    line_count = count_lines(path)
    limit = get_limit_for_file(path)

    return line_count <= limit, line_count, limit


def main() -> int:
    """Check all provided files and return exit code."""
    if len(sys.argv) < 2:
        print("Usage: check_file_size.py <file> [<file> ...]")
        return 0

    failures: List[Tuple[str, int, int]] = []

    for filepath in sys.argv[1:]:
        passes, line_count, limit = check_file(filepath)

        if not passes:
            failures.append((filepath, line_count, limit))

    if failures:
        print("\n❌ File size check failed! Files exceed line limits:\n")
        print(f"{'File':<60} {'Lines':<10} {'Limit':<10} {'Excess':<10}")
        print("=" * 90)

        for filepath, line_count, limit in failures:
            excess = line_count - limit
            print(f"{filepath:<60} {line_count:<10} {limit:<10} +{excess}")

        print(f"\n{len(failures)} file(s) exceed limits.")
        print("\nTo fix:")
        print("  1. Split large files into smaller modules")
        print("  2. Extract utilities to separate files")
        print("  3. Move logic from __init__.py to dedicated modules")
        print("\nFor more guidance, see: docs/04-development/05-code-standards.md")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
