"""
Authentication Router Tests.

Tests for:
- POST /api/v1/auth/register
- POST /api/v1/auth/login
- POST /api/v1/auth/refresh
- POST /api/v1/auth/logout
- GET /api/v1/auth/me
"""

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client() -> TestClient:
    """Create FastAPI test client."""
    app = create_app()
    return TestClient(app)


class TestRegisterEndpoint:
    """Test user registration endpoint."""

    async def test_register_success(self, client: TestClient):
        """Test successful user registration."""
        payload = {
            "email": "newuser@example.com",
            "full_name": "John Doe",
            "password": "SecurePass123!",
        }

        response = client.post("/api/v1/auth/register", json=payload)

        assert response.status_code in [status.HTTP_201_CREATED, status.HTTP_200_OK]
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert data["data"]["email"] == payload["email"]

    async def test_register_missing_email(self, client: TestClient):
        """Test registration fails with missing email."""
        payload = {
            "full_name": "John Doe",
            "password": "SecurePass123!",
        }

        response = client.post("/api/v1/auth/register", json=payload)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    async def test_register_invalid_password(self, client: TestClient):
        """Test registration fails with weak password."""
        payload = {
            "email": "user@example.com",
            "full_name": "John Doe",
            "password": "weak",
        }

        response = client.post("/api/v1/auth/register", json=payload)

        # Should fail validation
        assert response.status_code in [status.HTTP_400_BAD_REQUEST, status.HTTP_422_UNPROCESSABLE_ENTITY]


class TestLoginEndpoint:
    """Test user login endpoint."""

    async def test_login_success(self, client: TestClient):
        """Test successful login."""
        # First register a user
        register_payload = {
            "email": "user@example.com",
            "full_name": "John Doe",
            "password": "SecurePass123!",
        }
        client.post("/api/v1/auth/register", json=register_payload)

        # Then login
        login_payload = {
            "email": "user@example.com",
            "password": "SecurePass123!",
        }

        response = client.post("/api/v1/auth/login", json=login_payload)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        assert "data" in data
        assert "user" in data["data"]
        assert "tokens" in data["data"]
        assert "access_token" in data["data"]["tokens"]

    async def test_login_invalid_credentials(self, client: TestClient):
        """Test login fails with invalid credentials."""
        payload = {
            "email": "nonexistent@example.com",
            "password": "WrongPassword!",
        }

        response = client.post("/api/v1/auth/login", json=payload)

        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_400_BAD_REQUEST]

    async def test_login_missing_email(self, client: TestClient):
        """Test login fails with missing email."""
        payload = {
            "password": "SecurePass123!",
        }

        response = client.post("/api/v1/auth/login", json=payload)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class TestRefreshTokenEndpoint:
    """Test token refresh endpoint."""

    async def test_refresh_token_success(self, client: TestClient):
        """Test successful token refresh."""
        # Register and login first
        register_payload = {
            "email": "user@example.com",
            "full_name": "John Doe",
            "password": "SecurePass123!",
        }
        client.post("/api/v1/auth/register", json=register_payload)

        login_payload = {
            "email": "user@example.com",
            "password": "SecurePass123!",
        }
        login_response = client.post("/api/v1/auth/login", json=login_payload)
        refresh_token = login_response.json()["data"]["tokens"]["refresh_token"]

        # Refresh token
        refresh_payload = {"refresh_token": refresh_token}

        response = client.post("/api/v1/auth/refresh", json=refresh_payload)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        assert "access_token" in data["data"]

    async def test_refresh_invalid_token(self, client: TestClient):
        """Test refresh fails with invalid token."""
        payload = {"refresh_token": "invalid_token_xyz"}

        response = client.post("/api/v1/auth/refresh", json=payload)

        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_400_BAD_REQUEST]


class TestLogoutEndpoint:
    """Test logout endpoint."""

    async def test_logout_success(self, client: TestClient):
        """Test successful logout."""
        # Register and login first
        register_payload = {
            "email": "user@example.com",
            "full_name": "John Doe",
            "password": "SecurePass123!",
        }
        client.post("/api/v1/auth/register", json=register_payload)

        login_payload = {
            "email": "user@example.com",
            "password": "SecurePass123!",
        }
        login_response = client.post("/api/v1/auth/login", json=login_payload)
        access_token = login_response.json()["data"]["tokens"]["access_token"]

        # Logout
        response = client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {access_token}"},
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True

    async def test_logout_without_token(self, client: TestClient):
        """Test logout fails without authentication."""
        response = client.post("/api/v1/auth/logout")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestCurrentUserEndpoint:
    """Test get current user endpoint."""

    async def test_get_current_user_success(self, client: TestClient):
        """Test getting current user profile."""
        # Register and login first
        register_payload = {
            "email": "user@example.com",
            "full_name": "John Doe",
            "password": "SecurePass123!",
        }
        client.post("/api/v1/auth/register", json=register_payload)

        login_payload = {
            "email": "user@example.com",
            "password": "SecurePass123!",
        }
        login_response = client.post("/api/v1/auth/login", json=login_payload)
        access_token = login_response.json()["data"]["tokens"]["access_token"]

        # Get current user
        response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {access_token}"},
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["success"] is True
        assert data["data"]["email"] == "user@example.com"

    async def test_get_current_user_without_token(self, client: TestClient):
        """Test get current user fails without authentication."""
        response = client.get("/api/v1/auth/me")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
