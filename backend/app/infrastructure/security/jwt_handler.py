"""
JWT Token Management

Handles creation and validation of JWT access and refresh tokens.
"""

import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

import jwt

from app.application.common.exceptions import UnauthorizedException


class JWTConfig:
    """JWT configuration constants"""

    # Token settings — override these via environment variables in production
    SECRET_KEY: str = "changeme-use-env-var-in-production-min-32-chars!!"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60          # 1 hour
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30            # 30 days
    EMAIL_VERIFY_EXPIRE_HOURS: int = 24            # 24 hours
    PASSWORD_RESET_EXPIRE_HOURS: int = 1           # 1 hour

    # Token type identifiers stored in payload
    ACCESS_TOKEN_TYPE = "access"
    REFRESH_TOKEN_TYPE = "refresh"
    EMAIL_VERIFY_TYPE = "email_verify"
    PASSWORD_RESET_TYPE = "password_reset"


class JWTPayload:
    """JWT payload field names"""
    USER_ID = "sub"
    TOKEN_TYPE = "type"
    ISSUED_AT = "iat"
    EXPIRES_AT = "exp"
    JTI = "jti"         # JWT ID (unique per token, used for revocation)


class JWTHandler:
    """
    JWT token creation and validation
    
    All tokens carry: sub (user_id), type, iat, exp, jti
    """

    def __init__(self, config: Optional[JWTConfig] = None):
        self._cfg = config or JWTConfig()

    # ------------------------------------------------------------------ #
    # Token creation
    # ------------------------------------------------------------------ #

    def create_access_token(self, user_id: UUID) -> tuple[str, int]:
        """
        Create a JWT access token.
        
        Returns:
            (token_string, expires_in_seconds)
        """
        expires_in = self._cfg.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        token = self._encode(
            user_id=user_id,
            token_type=JWTConfig.ACCESS_TOKEN_TYPE,
            expires_delta=timedelta(minutes=self._cfg.ACCESS_TOKEN_EXPIRE_MINUTES),
        )
        return token, expires_in

    def create_refresh_token(self, user_id: UUID) -> str:
        """Create a JWT refresh token."""
        return self._encode(
            user_id=user_id,
            token_type=JWTConfig.REFRESH_TOKEN_TYPE,
            expires_delta=timedelta(days=self._cfg.REFRESH_TOKEN_EXPIRE_DAYS),
        )

    def create_email_verification_token(self, user_id: UUID) -> str:
        """Create a short-lived email verification token."""
        return self._encode(
            user_id=user_id,
            token_type=JWTConfig.EMAIL_VERIFY_TYPE,
            expires_delta=timedelta(hours=self._cfg.EMAIL_VERIFY_EXPIRE_HOURS),
        )

    def create_password_reset_token(self, user_id: UUID) -> str:
        """Create a short-lived password reset token."""
        return self._encode(
            user_id=user_id,
            token_type=JWTConfig.PASSWORD_RESET_TYPE,
            expires_delta=timedelta(hours=self._cfg.PASSWORD_RESET_EXPIRE_HOURS),
        )

    # ------------------------------------------------------------------ #
    # Token validation
    # ------------------------------------------------------------------ #

    def validate_access_token(self, token: str) -> UUID:
        """
        Validate access token and return user_id.
        
        Raises:
            UnauthorizedException: If token is invalid, expired, or wrong type.
        """
        payload = self._decode(token)
        self._assert_token_type(payload, JWTConfig.ACCESS_TOKEN_TYPE)
        return UUID(payload[JWTPayload.USER_ID])

    def validate_refresh_token(self, token: str) -> UUID:
        """Validate refresh token and return user_id."""
        payload = self._decode(token)
        self._assert_token_type(payload, JWTConfig.REFRESH_TOKEN_TYPE)
        return UUID(payload[JWTPayload.USER_ID])

    def validate_email_verification_token(self, token: str) -> UUID:
        """Validate email verification token and return user_id."""
        payload = self._decode(token)
        self._assert_token_type(payload, JWTConfig.EMAIL_VERIFY_TYPE)
        return UUID(payload[JWTPayload.USER_ID])

    def validate_password_reset_token(self, token: str) -> UUID:
        """Validate password reset token and return user_id."""
        payload = self._decode(token)
        self._assert_token_type(payload, JWTConfig.PASSWORD_RESET_TYPE)
        return UUID(payload[JWTPayload.USER_ID])

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #

    def _encode(
        self,
        user_id: UUID,
        token_type: str,
        expires_delta: timedelta,
    ) -> str:
        now = datetime.now(tz=timezone.utc)
        payload = {
            JWTPayload.USER_ID: str(user_id),
            JWTPayload.TOKEN_TYPE: token_type,
            JWTPayload.ISSUED_AT: now,
            JWTPayload.EXPIRES_AT: now + expires_delta,
            JWTPayload.JTI: secrets.token_hex(16),
        }
        return jwt.encode(payload, self._cfg.SECRET_KEY, algorithm=self._cfg.ALGORITHM)

    def _decode(self, token: str) -> dict:
        """Decode and validate a JWT, returning the payload."""
        try:
            return jwt.decode(
                token,
                self._cfg.SECRET_KEY,
                algorithms=[self._cfg.ALGORITHM],
            )
        except jwt.ExpiredSignatureError:
            raise UnauthorizedException("Token has expired")
        except jwt.InvalidTokenError as exc:
            raise UnauthorizedException(f"Invalid token: {exc}")

    @staticmethod
    def _assert_token_type(payload: dict, expected: str) -> None:
        if payload.get(JWTPayload.TOKEN_TYPE) != expected:
            raise UnauthorizedException(
                f"Expected token type '{expected}', got '{payload.get(JWTPayload.TOKEN_TYPE)}'"
            )
