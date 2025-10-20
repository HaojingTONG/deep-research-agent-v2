#!/usr/bin/env python3
"""Quick setup verification script."""

import sys
from pathlib import Path


def check_python_version():
    """Check Python version."""
    if sys.version_info < (3, 10):
        print("❌ Python 3.10+ is required")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor}")
    return True


def check_virtual_env():
    """Check if running in virtual environment."""
    in_venv = hasattr(sys, 'real_prefix') or (
        hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix
    )
    if in_venv:
        print("✅ Virtual environment is active")
    else:
        print("⚠️  Not in a virtual environment (recommended)")
    return True


def check_dependencies():
    """Check if key dependencies are installed."""
    missing = []
    dependencies = [
        'langgraph',
        'pydantic',
        'anthropic',
        'httpx',
        'trafilatura',
        'duckduckgo_search',
        'jinja2',
        'diskcache',
        'rich',
    ]

    for dep in dependencies:
        try:
            __import__(dep)
        except ImportError:
            missing.append(dep)

    if missing:
        print(f"❌ Missing dependencies: {', '.join(missing)}")
        print("   Run: pip install -e .")
        return False
    else:
        print("✅ All dependencies installed")
        return True


def check_env_file():
    """Check if .env file exists."""
    env_file = Path(".env")
    if env_file.exists():
        print("✅ .env file exists")
        # Check if API key is set
        content = env_file.read_text()
        if "ANTHROPIC_API_KEY=" in content and "your_api_key_here" not in content:
            print("✅ ANTHROPIC_API_KEY appears to be set")
        else:
            print("⚠️  ANTHROPIC_API_KEY may not be configured")
        return True
    else:
        print("⚠️  .env file not found")
        print("   Run: cp .env.example .env")
        return False


def check_directories():
    """Check if required directories exist."""
    required_dirs = [
        "src/data/runs",
        "src/data/cache",
    ]

    for dir_path in required_dirs:
        path = Path(dir_path)
        if not path.exists():
            print(f"⚠️  Creating {dir_path}")
            path.mkdir(parents=True, exist_ok=True)

    print("✅ Data directories ready")
    return True


def check_imports():
    """Test basic imports."""
    try:
        from src.core.state import ResearchState
        from src.core.llm import get_llm
        from src.pipelines.graph import create_research_graph
        print("✅ Core modules can be imported")
        return True
    except Exception as e:
        print(f"❌ Import error: {e}")
        return False


def main():
    """Run all checks."""
    print("=" * 60)
    print("Deep Research Agent - Setup Check")
    print("=" * 60)
    print()

    checks = [
        ("Python Version", check_python_version),
        ("Virtual Environment", check_virtual_env),
        ("Dependencies", check_dependencies),
        ("Environment File", check_env_file),
        ("Directories", check_directories),
    ]

    results = []
    for name, check_func in checks:
        print(f"\n{name}:")
        results.append(check_func())

    # Only check imports if dependencies are installed
    if results[2]:  # Dependencies check passed
        print("\nModule Imports:")
        results.append(check_imports())

    print("\n" + "=" * 60)
    if all(results):
        print("✅ All checks passed! Project is ready to run.")
        print("\nNext steps:")
        print("  1. Ensure ANTHROPIC_API_KEY is set in .env")
        print("  2. Run: python src/cli.py run \"Your question\"")
    else:
        print("⚠️  Some checks failed. Please fix the issues above.")
        print("\nQuick fix:")
        print("  1. ./setup.sh")
        print("  2. Edit .env with your API key")
    print("=" * 60)


if __name__ == "__main__":
    main()
