"""Unit tests for Email value object"""
import pytest
from app.domain.value_objects.email import Email


class TestEmailValidation:
    """Test email validation."""
    
    def test_valid_email(self):
        """Should accept valid email."""
        email = Email("user@example.com")
        assert str(email) == "user@example.com"
    
    def test_email_normalization(self):
        """Should normalize email to lowercase."""
        email = Email("User@EXAMPLE.COM")
        assert str(email) == "user@example.com"
    
    def test_empty_email_raises_error(self):
        """Should reject empty email."""
        with pytest.raises(ValueError, match="Email cannot be empty"):
            Email("")
    
    def test_invalid_format_raises_error(self):
        """Should reject invalid email format."""
        with pytest.raises(ValueError, match="Invalid email format"):
            Email("invalid-email")
    
    def test_email_too_long_raises_error(self):
        """Should reject email longer than 254 characters."""
        long_email = "a" * 250 + "@example.com"
        with pytest.raises(ValueError, match="Email is too long"):
            Email(long_email)
    
    def test_email_without_at_raises_error(self):
        """Should reject email without @."""
        with pytest.raises(ValueError, match="Invalid email format"):
            Email("userexample.com")
    
    def test_email_with_multiple_at_raises_error(self):
        """Should reject email with multiple @."""
        with pytest.raises(ValueError, match="Invalid email format"):
            Email("user@@example.com")


class TestEmailProperties:
    """Test email properties."""
    
    def test_local_part(self):
        """Should extract local part."""
        email = Email("user@example.com")
        assert email.local_part == "user"
    
    def test_domain(self):
        """Should extract domain."""
        email = Email("user@example.com")
        assert email.domain == "example.com"


class TestEmailImmutability:
    """Test email immutability."""
    
    def test_email_is_immutable(self):
        """Should not allow modification."""
        email = Email("user@example.com")
        with pytest.raises(Exception):  # FrozenInstanceError
            email.value = "new@example.com"


class TestEmailEquality:
    """Test email equality."""
    
    def test_equal_emails(self):
        """Should be equal if values match."""
        email1 = Email("user@example.com")
        email2 = Email("user@example.com")
        assert email1 == email2
    
    def test_different_emails(self):
        """Should not be equal if values differ."""
        email1 = Email("user1@example.com")
        email2 = Email("user2@example.com")
        assert email1 != email2
    
    def test_case_insensitive_equality(self):
        """Should be equal regardless of case (normalized)."""
        email1 = Email("User@Example.COM")
        email2 = Email("user@example.com")
        assert email1 == email2


class TestEmailUtilities:
    """Test email utility methods."""
    
    def test_is_valid_accepts_valid(self):
        """Should return True for valid email."""
        assert Email.is_valid("user@example.com")
    
    def test_is_valid_rejects_invalid(self):
        """Should return False for invalid email."""
        assert not Email.is_valid("invalid")
        assert not Email.is_valid("")
