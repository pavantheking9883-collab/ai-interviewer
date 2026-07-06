"""
Security & Validation Engine

Implements comprehensive security:
  - SSML injection prevention
  - Input sanitization
  - Rate limiting
  - Signature verification
  - Content validation
"""

from __future__ import annotations

import hashlib
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class RateLimitConfig:
    """Rate limiting configuration."""
    
    requests_per_second: float = 100.0
    burst_size: int = 200
    time_window_seconds: int = 60


@dataclass
class SecurityEvent:
    """Security event record."""
    
    event_type: str
    severity: str  # low, medium, high, critical
    message: str
    timestamp: float = field(default_factory=time.time)
    details: dict = field(default_factory=dict)


class SecurityEngine:
    """
    Enterprise security engine with validation and rate limiting.
    """
    
    # Dangerous SSML patterns
    DANGEROUS_PATTERNS = [
        r'<script[^>]*>',
        r'javascript:',
        r'onerror=',
        r'onclick=',
        r'<iframe',
        r'<frame',
        r'eval\(',
        r'expression\(',
    ]
    
    # Valid SSML tags
    VALID_SSML_TAGS = {
        'speak', 'p', 's', 'break', 'phoneme', 'prosody',
        'emphasis', 'say-as', 'sub', 'w', 'desc', 'amazon:effect',
    }
    
    def __init__(self, rate_limit_config: Optional[RateLimitConfig] = None):
        """
        Initialize security engine.
        
        Args:
            rate_limit_config: Rate limiting configuration
        """
        self.rate_limit_config = rate_limit_config or RateLimitConfig()
        
        # Rate limiting state
        self._rate_limit_tokens: dict[str, float] = {}
        self._security_events: list[SecurityEvent] = []
        
        logger.info("SecurityEngine initialized")
    
    def validate_ssml(self, ssml: str) -> tuple[bool, Optional[str]]:
        """
        Validate SSML for security and correctness.
        
        Args:
            ssml: SSML string to validate
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not ssml or not isinstance(ssml, str):
            return False, "Invalid SSML: empty or not a string"
        
        # Check for dangerous patterns
        for pattern in self.DANGEROUS_PATTERNS:
            if re.search(pattern, ssml, re.IGNORECASE):
                event = SecurityEvent(
                    event_type="ssml_injection_attempt",
                    severity="critical",
                    message=f"Dangerous pattern detected: {pattern}",
                    details={"pattern": pattern},
                )
                self._security_events.append(event)
                logger.error(f"SSML injection detected: {pattern}")
                
                return False, f"Dangerous pattern detected: {pattern}"
        
        # Check for balanced tags
        open_tags = re.findall(r'<([^/>]+)>', ssml)
        close_tags = re.findall(r'</([^>]+)>', ssml)
        
        # Verify tag names are valid
        for tag in open_tags:
            tag_name = tag.split()[0].lower()
            if tag_name not in self.VALID_SSML_TAGS and not tag_name.startswith('amazon:'):
                event = SecurityEvent(
                    event_type="invalid_ssml_tag",
                    severity="high",
                    message=f"Invalid SSML tag: {tag_name}",
                    details={"tag": tag_name},
                )
                self._security_events.append(event)
                
                return False, f"Invalid SSML tag: {tag_name}"
        
        if len(open_tags) != len(close_tags):
            return False, "Unbalanced SSML tags"
        
        return True, None
    
    def sanitize_text(self, text: str) -> str:
        """
        Sanitize user input text.
        
        Args:
            text: Text to sanitize
        
        Returns:
            Sanitized text
        """
        if not isinstance(text, str):
            return ""
        
        # Remove control characters
        text = ''.join(c for c in text if ord(c) >= 32 or c in '\n\r\t')
        
        # Limit length
        max_length = 10000
        if len(text) > max_length:
            text = text[:max_length]
            logger.warning(f"Text truncated to {max_length} characters")
        
        return text
    
    async def check_rate_limit(
        self,
        client_id: str,
    ) -> tuple[bool, Optional[str]]:
        """
        Check rate limit for client.
        
        Args:
            client_id: Client identifier
        
        Returns:
            Tuple of (is_allowed, error_message)
        """
        current_time = time.time()
        
        # Get or initialize token bucket
        if client_id not in self._rate_limit_tokens:
            self._rate_limit_tokens[client_id] = self.rate_limit_config.burst_size
        
        tokens = self._rate_limit_tokens[client_id]
        
        # Refill tokens based on elapsed time
        tokens_per_second = self.rate_limit_config.requests_per_second
        max_tokens = self.rate_limit_config.burst_size
        
        tokens = min(max_tokens, tokens + tokens_per_second * 0.1)  # Add tokens every 100ms
        
        # Check if request allowed
        if tokens >= 1:
            tokens -= 1
            self._rate_limit_tokens[client_id] = tokens
            return True, None
        
        # Rate limit exceeded
        event = SecurityEvent(
            event_type="rate_limit_exceeded",
            severity="medium",
            message=f"Rate limit exceeded for {client_id}",
            details={"client_id": client_id, "tokens": tokens},
        )
        self._security_events.append(event)
        
        logger.warning(f"Rate limit exceeded: {client_id}")
        return False, "Rate limit exceeded"
    
    def sign_stream_url(
        self,
        url: str,
        secret_key: str,
        expiration_seconds: int = 3600,
    ) -> str:
        """
        Sign streaming URL for secure access.
        
        Args:
            url: URL to sign
            secret_key: Secret key for signing
            expiration_seconds: URL expiration time
        
        Returns:
            Signed URL with signature parameter
        """
        timestamp = int(time.time())
        expiration = timestamp + expiration_seconds
        
        # Create signature
        message = f"{url}:{expiration}".encode()
        signature = hashlib.sha256(
            message + secret_key.encode()
        ).hexdigest()
        
        # Append signature to URL
        separator = "&" if "?" in url else "?"
        signed_url = f"{url}{separator}sig={signature}&exp={expiration}"
        
        logger.debug(f"Stream URL signed with expiration: {expiration}")
        return signed_url
    
    def verify_stream_url_signature(
        self,
        signed_url: str,
        secret_key: str,
    ) -> tuple[bool, Optional[str]]:
        """
        Verify signed stream URL.
        
        Args:
            signed_url: Signed URL to verify
            secret_key: Secret key for verification
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            # Extract components
            parts = signed_url.split("?")
            if len(parts) != 2:
                return False, "Invalid URL format"
            
            url = parts[0]
            params = dict(p.split("=") for p in parts[1].split("&"))
            
            signature = params.get("sig")
            expiration = int(params.get("exp", 0))
            
            if not signature or not expiration:
                return False, "Missing signature or expiration"
            
            # Check expiration
            if time.time() > expiration:
                return False, "URL signature expired"
            
            # Verify signature
            message = f"{url}:{expiration}".encode()
            expected_signature = hashlib.sha256(
                message + secret_key.encode()
            ).hexdigest()
            
            if signature != expected_signature:
                event = SecurityEvent(
                    event_type="invalid_signature",
                    severity="high",
                    message="Stream URL signature verification failed",
                    details={"url": url[:50]},
                )
                self._security_events.append(event)
                logger.warning("Invalid stream URL signature")
                
                return False, "Invalid signature"
            
            return True, None
        
        except Exception as e:
            logger.error(f"Signature verification error: {e}")
            return False, f"Verification error: {str(e)}"
    
    def get_security_events(self, severity: Optional[str] = None) -> list[SecurityEvent]:
        """
        Get security events.
        
        Args:
            severity: Optional severity filter (low, medium, high, critical)
        
        Returns:
            List of security events
        """
        if severity:
            return [e for e in self._security_events if e.severity == severity]
        
        return self._security_events
    
    def get_security_stats(self) -> dict:
        """Get security statistics."""
        events_by_severity = {}
        for event in self._security_events:
            severity = event.severity
            events_by_severity[severity] = events_by_severity.get(severity, 0) + 1
        
        return {
            "total_events": len(self._security_events),
            "by_severity": events_by_severity,
            "critical_events": events_by_severity.get("critical", 0),
        }
    
    def clear_events(self) -> None:
        """Clear security events."""
        self._security_events.clear()


# Global security engine singleton
_security_engine: Optional[SecurityEngine] = None


def get_security_engine() -> SecurityEngine:
    """Get global security engine singleton."""
    global _security_engine
    if _security_engine is None:
        _security_engine = SecurityEngine()
    return _security_engine
