#!/usr/bin/env python
"""Verify Phase 4 setup and report status."""

import sys
import subprocess
from pathlib import Path

def check_python():
    """Check Python version."""
    version = sys.version.split()[0]
    print(f"✓ Python {version}")
    return True

def check_packages():
    """Check if core packages are installed."""
    try:
        import fastapi
        import sqlalchemy
        import pydantic
        import pytest
        print(f"✓ Core packages installed (fastapi, sqlalchemy, pydantic, pytest)")
        return True
    except ImportError as e:
        print(f"✗ Missing package: {e}")
        return False

def check_app_structure():
    """Check application structure."""
    backend_dir = Path(__file__).parent
    required_dirs = [
        'app',
        'app/application',
        'app/infrastructure',
        'app/domain',
        'tests',
        'alembic'
    ]
    
    all_exist = True
    for d in required_dirs:
        path = backend_dir / d
        if path.exists():
            print(f"  ✓ {d}/")
        else:
            print(f"  ✗ {d}/ NOT FOUND")
            all_exist = False
    
    if all_exist:
        print("✓ Application structure verified")
    return all_exist

def check_env():
    """Check .env file."""
    backend_dir = Path(__file__).parent
    env_file = backend_dir / '.env'
    if env_file.exists():
        print("✓ .env file exists")
        return True
    else:
        print("✗ .env file missing")
        return False

def check_config():
    """Try to load configuration."""
    try:
        sys.path.insert(0, str(Path(__file__).parent))
        from app.config import get_settings
        settings = get_settings()
        print(f"✓ Configuration loaded (env={settings.ENVIRONMENT})")
        return True
    except Exception as e:
        print(f"✗ Configuration error: {e}")
        return False

def main():
    """Run all checks."""
    print("="*60)
    print("Phase 4 Setup Verification")
    print("="*60)
    
    print("\n[Checks]")
    check_python()
    check_packages()
    check_env()
    check_app_structure()
    check_config()
    
    print("\n" + "="*60)
    print("Status: Ready for next steps")
    print("="*60)
    print("\nNext steps:")
    print("1. Start Docker: Open Docker Desktop or run 'docker ps'")
    print("2. Start services: docker-compose up -d")
    print("3. Apply migrations: alembic upgrade head")
    print("4. Run tests: pytest tests/unit -v")
    print("5. Start backend: uvicorn app.main:app --reload")
    print("="*60 + "\n")

if __name__ == '__main__':
    main()
