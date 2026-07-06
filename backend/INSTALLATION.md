# Installation Guide

## Prerequisites

Before you begin, ensure you have the following installed:

### Required

1. **Python 3.11 or higher**
   - Download from: https://www.python.org/downloads/
   - During installation, check "Add Python to PATH"
   - Verify: `python --version`

2. **uv (Python package manager)**
   ```bash
   pip install uv
   ```
   - Verify: `uv --version`

### Optional (for Docker)

3. **Docker Desktop**
   - Download from: https://www.docker.com/products/docker-desktop
   - Includes Docker Compose
   - Verify: `docker --version` and `docker-compose --version`

## Installation Steps

### Option 1: Local Development (Recommended for Phase 0+1)

1. **Navigate to backend directory**
   ```bash
   cd backend
   ```

2. **Install dependencies using uv**
   ```bash
   uv pip install -e ".[dev]"
   ```
   
   This will install:
   - All production dependencies
   - Development tools (pytest, ruff, mypy)
   - The application in editable mode

3. **Create environment file**
   ```bash
   cp .env.example .env
   ```

4. **Verify installation**
   ```bash
   pytest tests/test_scaffold.py -v
   ```

   Expected output: All import tests should pass

5. **Run the development server**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

6. **Verify the server**
   - Open browser: http://localhost:8000/health
   - Expected: `{"status": "healthy", "environment": "development"}`
   - API Docs: http://localhost:8000/docs

### Option 2: Docker Development

1. **Build and start containers**
   ```bash
   docker-compose up -d
   ```

2. **View logs**
   ```bash
   docker-compose logs -f api
   ```

3. **Verify health**
   ```bash
   curl http://localhost:8000/health
   ```

4. **Stop containers**
   ```bash
   docker-compose down
   ```

## Makefile Commands (Linux/Mac/Git Bash)

If you have `make` available:

```bash
# Install dependencies
make install

# Run development server
make dev

# Run tests
make test

# Lint code
make lint

# Format code
make format

# Type check
make type-check

# Docker operations
make docker-build
make docker-up
make docker-down
make docker-logs

# Clean cache
make clean
```

## Windows Equivalents (without make)

```powershell
# Install dependencies
uv pip install -e ".[dev]"

# Run development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Run tests
pytest tests/ -v --cov=app --cov-report=html --cov-report=term

# Lint code
ruff check app/ tests/

# Format code
ruff format app/ tests/

# Type check
mypy app/

# Docker operations
docker-compose up -d
docker-compose down
docker-compose logs -f
```

## Verification Checklist

After installation, verify the following:

- [ ] Python 3.11+ is installed and in PATH
- [ ] uv is installed
- [ ] All dependencies installed without errors
- [ ] `.env` file exists (copied from `.env.example`)
- [ ] Scaffold tests pass: `pytest tests/test_scaffold.py -v`
- [ ] Development server starts without errors
- [ ] Health check endpoint returns 200: http://localhost:8000/health
- [ ] API documentation is accessible: http://localhost:8000/docs

## Troubleshooting

### Python not found
- Ensure Python is installed and added to PATH
- On Windows, check "Add Python to PATH" during installation
- Restart your terminal after installation

### uv not found
```bash
pip install uv
```

### Import errors
```bash
# Reinstall dependencies
uv pip install -e ".[dev]" --force-reinstall
```

### Port 8000 already in use
```bash
# Use a different port
uvicorn app.main:app --reload --port 8001
```

### Docker issues
- Ensure Docker Desktop is running
- Check ports 8000, 5432, 6379 are available
- Try: `docker-compose down -v` then `docker-compose up -d`

## Next Steps

Once installation is complete:

1. Review the [README.md](README.md) for project overview
2. Check [SDS.md](../SDS.md) for system architecture
3. Review [EIP.md](../EIP.md) for implementation roadmap
4. Start with Phase 2 implementation (see EIP.md)

## Support

For issues:
1. Check troubleshooting section above
2. Verify all prerequisites are installed
3. Check logs: `docker-compose logs` or console output
4. Review error messages carefully
