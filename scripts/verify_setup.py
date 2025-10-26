#!/usr/bin/env python3
"""
Setup verification script for Lugar.

Checks that all required components are properly installed and configured.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def check_environment():
    """Check environment variables."""
    print("🔍 Checking environment variables...")

    from src.config import settings

    required_vars = {
        "DATABASE_URL": settings.DATABASE_URL,
        "TELEGRAM_BOT_TOKEN": settings.TELEGRAM_BOT_TOKEN,
    }

    missing = []
    for var, value in required_vars.items():
        if "your_" in value or not value:
            missing.append(var)
            print(f"  ❌ {var}: Not configured")
        else:
            # Show partial value for security
            display_value = value[:20] + "..." if len(value) > 20 else value
            print(f"  ✅ {var}: {display_value}")

    if missing:
        print(f"\n⚠️  Missing configuration: {', '.join(missing)}")
        print("Please update your .env file with actual values.")
    else:
        print("✅ All required environment variables configured\n")

    return len(missing) == 0


def check_database():
    """Check database connection."""
    print("🔍 Checking database connection...")

    try:
        from src.database import health_check

        if health_check():
            print("✅ Database connection successful\n")
            return True
        else:
            print("❌ Database connection failed\n")
            return False
    except Exception as e:
        print(f"❌ Database check error: {e}\n")
        return False


def check_tables():
    """Check database tables exist."""
    print("🔍 Checking database tables...")

    try:
        from src.database import Listing, Notification, ScrapingRun, get_db_session

        with next(get_db_session()) as session:
            # Try to query each table
            session.query(Listing).count()
            print("  ✅ listings table exists")

            session.query(ScrapingRun).count()
            print("  ✅ scraping_runs table exists")

            session.query(Notification).count()
            print("  ✅ notifications table exists")

        print("✅ All database tables exist\n")
        return True

    except Exception as e:
        print(f"❌ Table check error: {e}\n")
        return False


def check_redis():
    """Check Redis connection."""
    print("🔍 Checking Redis connection...")

    try:
        import redis

        from src.config import settings

        if settings.REDIS_URL:
            r = redis.from_url(settings.REDIS_URL)
            r.ping()
            print("✅ Redis connection successful\n")
            return True
        else:
            print("⚠️  Redis not configured (optional)\n")
            return True

    except Exception as e:
        print(f"⚠️  Redis check error: {e} (optional)\n")
        return True  # Redis is optional


def check_dependencies():
    """Check critical Python packages."""
    print("🔍 Checking critical dependencies...")

    critical_packages = [
        "fastapi",
        "sqlalchemy",
        "alembic",
        "curl_cffi",
        "anthropic",
        "telegram",
        "structlog",
        "sentry_sdk",
        "prometheus_client",
    ]

    missing = []
    for package in critical_packages:
        try:
            __import__(package)
            print(f"  ✅ {package}")
        except ImportError:
            missing.append(package)
            print(f"  ❌ {package}: Not installed")

    if missing:
        print(f"\n❌ Missing packages: {', '.join(missing)}")
        print("Run: pip install -r requirements.txt")
        return False
    else:
        print("✅ All critical dependencies installed\n")
        return True


def check_config_files():
    """Check configuration files exist."""
    print("🔍 Checking configuration files...")

    required_files = [
        Path(".env"),
        Path("config/preferences.json"),
        Path("config/scrapers.json"),
    ]

    missing = []
    for file_path in required_files:
        if file_path.exists():
            print(f"  ✅ {file_path}")
        else:
            missing.append(str(file_path))
            print(f"  ❌ {file_path}: Not found")

    if missing:
        print(f"\n❌ Missing files: {', '.join(missing)}")
        return False
    else:
        print("✅ All configuration files exist\n")
        return True


def main():
    """Run all checks."""
    print("\n" + "=" * 60)
    print("Lugar Setup Verification")
    print("=" * 60 + "\n")

    checks = [
        ("Configuration Files", check_config_files),
        ("Dependencies", check_dependencies),
        ("Environment Variables", check_environment),
        ("Database Connection", check_database),
        ("Database Tables", check_tables),
        ("Redis Connection", check_redis),
    ]

    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"❌ {name} check failed: {e}\n")
            results.append((name, False))

    # Summary
    print("=" * 60)
    print("Summary")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {name}")

    print(f"\nPassed: {passed}/{total}")

    if passed == total:
        print("\n🎉 All checks passed! Lugar is ready to use.")
        print("\nNext steps:")
        print("  1. Update .env with your Telegram bot token and Anthropic API key")
        print("  2. Run scheduler: python -m src.scheduler")
        print("  3. Or run API: python -m src.main")
        return 0
    else:
        print("\n⚠️  Some checks failed. Please fix the issues above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
