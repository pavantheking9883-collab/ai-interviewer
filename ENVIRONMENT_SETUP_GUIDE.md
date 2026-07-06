# Environment Setup Guide for Phase 4 Runtime Verification

**Last Updated:** 2026-07-05  
**Platform:** Windows (PowerShell/Command Prompt)  
**Estimated Time:** 30-45 minutes

---

## Overview

This guide walks through setting up a complete development environment to run Phase 4 on Windows. After completing these steps, you'll be able to:

- ✅ Run unit and integration tests
- ✅ Start the FastAPI backend
- ✅ Access Swagger UI (`/docs`)
- ✅ Call health endpoints
- ✅ Proceed to Phase 5 development

---

## Part 1: Install Python

### Step 1.1: Download Python

1. Visit https://www.python.org/downloads/
2. Download **Python 3.11** or later (3.12+ recommended)
3. Run the installer

### Step 1.2: Install Python (Important!)

When running the installer:

1. ✅ **CHECK "Add Python to PATH"** (crucial!)
2. ✅ **CHECK "Install pip"** (needed for packages)
3. Click "Install Now"

### Step 1.3: Verify Installation

Open PowerShell and run:

```powershell
python --version
pip --version
```

**Expected Output:**
```
Python 3.11.0 (or higher)
pip 23.0 (or higher)
```

**If not recognized:**
- Restart PowerShell or your entire computer
- If still not working, reinstall Python and ensure "Add Python to PATH" is checked

---

## Part 2: Install Docker

### Step 2.1: Download Docker Desktop

1. Visit https://www.docker.com/products/docker-desktop
2. Click "Download for Windows"
3. Run the installer (requires administrator)

### Step 2.2: Install Docker Desktop

1. Follow the installation wizard
2. Accept default settings
3. Choose "Install" when prompted

### Step 2.3: Start Docker

1. After installation completes, Docker Desktop should launch automatically
2. You'll see a Docker icon in the system tray (bottom right)
3. If not running, click the icon to start it
4. Wait 1-2 minutes for Docker daemon to fully start

### Step 2.4: Verify Installation

Open PowerShell and run:

```powershell
docker --version
docker ps
```

**Expected Output:**
```
Docker version 24.0.0 (or higher)

CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES
(empty list - no containers running yet)
```

---

## Part 3: Clone/Setup Project

### Step 3.1: Navigate to Project

```powershell
cd "C:\Users\pavan\Downloads\ai interviewer\backend"
```

### Step 3.2: Create Python Virtual Environment (Recommended)

```powershell
# Create venv
python -m venv venv

# Activate venv
.\venv\Scripts\Activate.ps1
```

**Expected:** Your PowerShell prompt should show `(venv)` prefix

If activation script fails, you may need to allow script execution:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
# Then run the activation command again
```

### Step 3.3: Upgrade pip

```powershell
python -m pip install --upgrade pip
```

---

## Part 4: Install Project Dependencies

### Step 4.1: Install from pyproject.toml

```powershell
# Navigate to backend directory
cd "C:\Users\pavan\Downloads\ai interviewer\backend"

# Install all dependencies including dev tools
pip install -e ".[dev]"
```

**This will install ~40 packages (takes 3-5 minutes)**

**Expected packages include:**
- fastapi, uvicorn (web framework)
- sqlalchemy, asyncpg (database)
- pydantic (validation)
- pytest, pytest-asyncio (testing)
- ruff, mypy (code quality)
- And others (see pyproject.toml)

### Step 4.2: Verify Installation

```powershell
python -c "import fastapi; print(f'FastAPI {fastapi.__version__}')"
python -c "import sqlalchemy; print(f'SQLAlchemy {sqlalchemy.__version__}')"
python -c "import pydantic; print(f'Pydantic {pydantic.__version__}')"
```

**Expected:** All imports succeed, versions displayed

---

## Part 5: Configure Environment

### Step 5.1: Create .env File

```powershell
cd "C:\Users\pavan\Downloads\ai interviewer\backend"

# Copy template to .env
Copy-Item .env.example .env
```

### Step 5.2: Review .env Configuration

Open `.env` in a text editor and verify these settings (defaults are usually fine):

```env
# Application
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG

# Database (Docker will provide)
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/ai_interview_dev

# Redis (Docker will provide)
REDIS_URL=redis://localhost:6379/0

# Secret key (any random string, dev only)
SECRET_KEY=your-secret-key-change-in-production-min-32-chars

# LLM (optional for Phase 4, needed for Phase 5)
GEMINI_API_KEY=
GOOGLE_API_KEY=
```

**Most settings can stay as-is for development.**

---

## Part 6: Start Docker Services

### Step 6.1: Start PostgreSQL and Redis

```powershell
cd "C:\Users\pavan\Downloads\ai interviewer\backend"

# Start services in background
docker-compose up -d
```

**Expected Output:**
```
Creating ai-interview-db ...
Creating ai-interview-redis ...
Creating ai-interview-db ... done
Creating ai-interview-redis ... done
```

### Step 6.2: Verify Services Started

```powershell
# List running containers
docker-compose ps
```

**Expected Output:**
```
NAME                COMMAND                  SERVICE   STATUS
ai-interview-db     "docker-entrypoint.s…"   db        Up 2 seconds
ai-interview-redis  "redis-server --appen…"  redis     Up 1 second
```

### Step 6.3: Wait for Services to Be Healthy

Services need a few seconds to fully initialize:

```powershell
# Wait ~10 seconds, then test database
docker-compose exec db pg_isready -U postgres
```

**Expected Output:**
```
accepting connections
```

---

## Part 7: Apply Database Migrations

### Step 7.1: Run Migrations

```powershell
cd "C:\Users\pavan\Downloads\ai interviewer\backend"

# Apply all pending migrations
alembic upgrade head
```

**Expected Output:**
```
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl with target database 'postgresql+asyncpg://postgres:postgres@localhost:5432/ai_interview_dev'
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.migration] Running upgrade 001_initial -> 002_phase_2 ...
INFO  [alembic.migration] Running upgrade 002_phase_2 -> 003_phase_3 ...
INFO  [alembic.migration] Running upgrade 003_phase_3 -> 004_phase_4 ...
```

### Step 7.2: Verify Migrations Applied

```powershell
# Query database to see tables
docker-compose exec db psql -U postgres -d ai_interview_dev -c "\dt"
```

**Expected:** List of tables (users, resumes, interviews, questions, answers, scores, reports, etc.)

---

## Part 8: Run Tests

### Step 8.1: Run Unit Tests (Fast, No DB)

```powershell
cd "C:\Users\pavan\Downloads\ai interviewer\backend"

# Run only unit tests
pytest tests/unit -v
```

**Expected:**
- Tests execute in < 10 seconds
- All tests pass (green checkmarks)
- Output shows test count and coverage

### Step 8.2: Run Integration Tests (With DB)

```powershell
# Run only integration tests
pytest tests/integration -v
```

**Expected:**
- Tests execute in 30-60 seconds
- All tests pass
- Database queries succeed

### Step 8.3: Run All Tests with Coverage

```powershell
# Run all tests with coverage report
pytest tests/ -v --cov=app --cov-report=html --cov-report=term

# View HTML coverage report
.\htmlcov\index.html  # Opens in browser
```

**Expected:**
- Coverage ≥ 80%
- All tests pass
- No warnings

---

## Part 9: Run Static Analysis

### Step 9.1: Lint Code (Ruff)

```powershell
cd "C:\Users\pavan\Downloads\ai interviewer\backend"

# Check for linting issues
ruff check app tests
```

**Expected:** No output (all checks pass)

**If issues found:** Fix with:
```powershell
ruff check app tests --fix
```

### Step 9.2: Format Code (Ruff)

```powershell
# Auto-format code
ruff format app tests

# Verify formatting
ruff check app tests
```

### Step 9.3: Type Check (MyPy)

```powershell
# Run type checker
mypy app
```

**Expected:** No output or only expected type issues (suppress with # type: ignore)

---

## Part 10: Start FastAPI Backend

### Step 10.1: Start Development Server

```powershell
cd "C:\Users\pavan\Downloads\ai interviewer\backend"

# Start with hot reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Expected Output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
INFO:     Starting AI Interview Platform backend
  environment=development version=1.0.0 debug=true
```

### Step 10.2: Test Health Endpoint

Open a **NEW PowerShell window** (keep the server running):

```powershell
# Test health endpoint
curl http://localhost:8000/health

# OR use Invoke-WebRequest (native PowerShell)
Invoke-WebRequest http://localhost:8000/health | ConvertFrom-Json | Format-List
```

**Expected Response:**
```json
{
  "status": "ok",
  "environment": "development",
  "database": "connected",
  "timestamp": "2026-07-05T12:34:56Z"
}
```

---

## Part 11: Access Swagger UI

### Step 11.1: Open Swagger Documentation

1. Open browser: http://localhost:8000/docs
2. You should see the Swagger UI interface
3. Health endpoints should be visible

### Step 11.2: Verify OpenAPI Schema

```powershell
# Get OpenAPI schema
Invoke-WebRequest http://localhost:8000/openapi.json | ConvertFrom-Json | Format-List
```

**Expected:** Valid OpenAPI 3.0.0 specification

---

## Part 12: Final Verification Checklist

### ✅ Application Running
- [x] Python installed
- [x] Docker running  
- [x] Dependencies installed
- [x] .env configured
- [x] PostgreSQL running
- [x] Redis running
- [x] Migrations applied
- [x] Tests passing
- [x] Static analysis passing
- [x] FastAPI started
- [x] Health endpoint responds
- [x] Swagger UI accessible

### URLs to Test

| Feature | URL | Expected Response |
|---------|-----|-------------------|
| Health | http://localhost:8000/health | `{"status": "ok"}` |
| Swagger UI | http://localhost:8000/docs | Interactive API docs |
| ReDoc | http://localhost:8000/redoc | Alternative API docs |
| OpenAPI Schema | http://localhost:8000/openapi.json | Valid JSON schema |

---

## Troubleshooting

### Problem: "Python not recognized"
**Solution:** Restart PowerShell or computer after installation

### Problem: "Docker daemon not running"
**Solution:** Click Docker icon in system tray to start it

### Problem: "Port 8000 already in use"
**Solution:** 
```powershell
# Kill existing process
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Or use different port
uvicorn app.main:app --port 8001
```

### Problem: "Database connection refused"
**Solution:**
```powershell
# Restart Docker services
docker-compose down
docker-compose up -d

# Wait 10 seconds
Start-Sleep -Seconds 10

# Run migrations again
alembic upgrade head
```

### Problem: "Migrations failed"
**Solution:**
```powershell
# Check migration status
alembic current

# Reset to base (only in dev!)
alembic downgrade base

# Reapply all migrations
alembic upgrade head
```

### Problem: "Tests failing"
**Solution:**
1. Verify database is running: `docker-compose ps`
2. Verify migrations applied: `alembic current`
3. Check logs: `docker-compose logs db`
4. Run single test with verbose output: `pytest tests/unit/test_auth_service.py -vv`

---

## Commands Reference

### Development Server
```powershell
# Start with hot reload (development)
uvicorn app.main:app --reload

# Start production mode
uvicorn app.main:app --workers 4

# Specific port
uvicorn app.main:app --port 8001
```

### Testing
```powershell
# All tests
pytest

# Only unit tests
pytest tests/unit

# Only integration tests
pytest tests/integration

# With coverage
pytest --cov=app --cov-report=html

# Specific test file
pytest tests/unit/test_auth_service.py -v

# Specific test
pytest tests/unit/test_auth_service.py::TestAuthService::test_register -v
```

### Code Quality
```powershell
# Lint
ruff check app tests

# Fix lint
ruff check app tests --fix

# Format
ruff format app tests

# Type check
mypy app

# All checks
ruff check app tests && mypy app && echo "All checks passed!"
```

### Docker
```powershell
# Start services
docker-compose up -d

# Stop services
docker-compose down

# View logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f db

# Execute command in container
docker-compose exec db psql -U postgres -d ai_interview_dev

# Restart service
docker-compose restart db
```

### Database
```powershell
# Apply migrations
alembic upgrade head

# Create new migration
alembic revision --autogenerate -m "Description"

# Check migration status
alembic current

# Rollback one migration
alembic downgrade -1
```

---

## After Setup Complete

### What's Ready
- ✅ Full development environment
- ✅ All Phase 4 application services
- ✅ Unit tests and integration tests
- ✅ FastAPI framework configured
- ✅ Database and caching layer

### What's Coming (Phase 5)
- 🔲 REST API routes
- 🔲 WebSocket infrastructure
- 🔲 Authentication endpoints
- 🔲 LLM integration
- 🔲 Speech-to-Text/Text-to-Speech

### Next Command
Once everything is verified as working:

1. Stop FastAPI: Press `Ctrl+C`
2. Keep Docker services running
3. Proceed to Phase 5 implementation

---

## Support & Debugging

### Common Issues

**Issue:** Permission denied when running PowerShell script
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**Issue:** Virtual environment activation fails
```powershell
# Delete old venv
Remove-Item -Recurse -Force venv

# Create new one
python -m venv venv

# Activate
.\venv\Scripts\Activate.ps1
```

**Issue:** Database appears corrupted
```powershell
# Stop everything
docker-compose down -v  # -v removes volumes!

# Start fresh
docker-compose up -d
alembic upgrade head
```

---

## Performance Expectations

After full setup, expect:

| Operation | Time | Notes |
|-----------|------|-------|
| Health endpoint | 50ms | Includes DB ping |
| Unit tests | 10s | All 20+ tests |
| Integration tests | 30s | Database queries |
| Full test suite | 45s | With coverage report |
| Startup time | 3s | Full startup + ready |
| Graceful shutdown | 2s | Connection cleanup |

---

**Setup Complete!** 🎉

You now have a fully functional development environment for Phase 4. Proceed to Phase 5 implementation.
