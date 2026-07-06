"""
WebSocket message protocol with versioned schemas.

Strongly typed messages for bidirectional communication.
"""

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class MessageVersion(str, Enum):
    """Protocol version."""

    V1 = "1.0.0"


# =============================================================================
# Client → Server Messages
# =============================================================================


class ClientMessageType(str, Enum):
    """Client message types."""

    CONNECT = "CONNECT"
    READY = "READY"
    START = "START"
    PAUSE = "PAUSE"
    RESUME = "RESUME"
    STOP = "STOP"
    ANSWER = "ANSWER"
    PING = "PING"
    HEARTBEAT = "HEARTBEAT"


class ClientMessage(BaseModel):
    """Base client message."""

    type: ClientMessageType = Field(..., description="Message type")
    session_id: str = Field(..., description="Session ID")
    version: str = Field(default=MessageVersion.V1.value, description="Protocol version")
    timestamp: float = Field(..., description="Unix timestamp")
    data: Optional[dict[str, Any]] = Field(None, description="Additional data")

    class Config:
        json_schema_extra = {
            "example": {
                "type": "CONNECT",
                "session_id": "uuid-123",
                "version": "1.0.0",
                "timestamp": 1234567890.0,
                "data": None,
            }
        }


class ConnectMessage(ClientMessage):
    """Connect to interview session."""

    type: ClientMessageType = ClientMessageType.CONNECT

    class Config:
        json_schema_extra = {
            "example": {
                "type": "CONNECT",
                "session_id": "uuid-123",
                "version": "1.0.0",
                "timestamp": 1234567890.0,
            }
        }


class ReadyMessage(ClientMessage):
    """Signal ready to start interview."""

    type: ClientMessageType = ClientMessageType.READY


class StartMessage(ClientMessage):
    """Start interview."""

    type: ClientMessageType = ClientMessageType.START


class PauseMessage(ClientMessage):
    """Pause interview."""

    type: ClientMessageType = ClientMessageType.PAUSE


class ResumeMessage(ClientMessage):
    """Resume interview."""

    type: ClientMessageType = ClientMessageType.RESUME


class StopMessage(ClientMessage):
    """Stop/end interview."""

    type: ClientMessageType = ClientMessageType.STOP


class AnswerMessage(ClientMessage):
    """Submit user answer."""

    type: ClientMessageType = ClientMessageType.ANSWER
    data: dict[str, Any] = Field(
        ...,
        description="Answer data (text, audio metadata, etc.)",
    )


class PingMessage(ClientMessage):
    """Ping server."""

    type: ClientMessageType = ClientMessageType.PING


class HeartbeatMessage(ClientMessage):
    """Heartbeat to keep connection alive."""

    type: ClientMessageType = ClientMessageType.HEARTBEAT


# =============================================================================
# Server → Client Messages
# =============================================================================


class ServerMessageType(str, Enum):
    """Server message types."""

    CONNECTED = "CONNECTED"
    ACK = "ACK"
    STATE_UPDATE = "STATE_UPDATE"
    QUESTION = "QUESTION"
    WARNING = "WARNING"
    ERROR = "ERROR"
    PONG = "PONG"
    RECONNECT = "RECONNECT"
    SESSION_STARTED = "SESSION_STARTED"
    SESSION_ENDED = "SESSION_ENDED"
    PAUSED = "PAUSED"
    RESUMED = "RESUMED"


class ServerMessage(BaseModel):
    """Base server message."""

    type: ServerMessageType = Field(..., description="Message type")
    session_id: str = Field(..., description="Session ID")
    version: str = Field(default=MessageVersion.V1.value, description="Protocol version")
    timestamp: float = Field(..., description="Unix timestamp")
    data: Optional[dict[str, Any]] = Field(None, description="Additional data")

    class Config:
        json_schema_extra = {
            "example": {
                "type": "CONNECTED",
                "session_id": "uuid-123",
                "version": "1.0.0",
                "timestamp": 1234567890.0,
                "data": None,
            }
        }


class ConnectedMessage(ServerMessage):
    """Connection established."""

    type: ServerMessageType = ServerMessageType.CONNECTED
    data: dict[str, Any] = Field(
        default_factory=dict,
        description="Connection info (connection_id, heartbeat_interval, etc.)",
    )


class AckMessage(ServerMessage):
    """Acknowledge client message."""

    type: ServerMessageType = ServerMessageType.ACK
    data: dict[str, Any] = Field(
        default_factory=dict,
        description="Acknowledgment data (message_type, status, etc.)",
    )


class StateUpdateMessage(ServerMessage):
    """Session state update."""

    type: ServerMessageType = ServerMessageType.STATE_UPDATE
    data: dict[str, Any] = Field(
        ...,
        description="State data (status, stage, session info, etc.)",
    )


class QuestionMessage(ServerMessage):
    """New question from interviewer."""

    type: ServerMessageType = ServerMessageType.QUESTION
    data: dict[str, Any] = Field(
        ...,
        description="Question data (text, question_id, sequence_number, etc.)",
    )


class WarningMessage(ServerMessage):
    """Warning message."""

    type: ServerMessageType = ServerMessageType.WARNING
    data: dict[str, Any] = Field(
        ...,
        description="Warning details (code, message, etc.)",
    )


class ErrorMessage(ServerMessage):
    """Error message."""

    type: ServerMessageType = ServerMessageType.ERROR
    data: dict[str, Any] = Field(
        ...,
        description="Error details (code, message, recoverable, etc.)",
    )


class PongMessage(ServerMessage):
    """Pong response."""

    type: ServerMessageType = ServerMessageType.PONG


class ReconnectMessage(ServerMessage):
    """Signal client to reconnect."""

    type: ServerMessageType = ServerMessageType.RECONNECT
    data: dict[str, Any] = Field(
        default_factory=dict,
        description="Reconnect info (reason, backoff_ms, etc.)",
    )


class SessionStartedMessage(ServerMessage):
    """Interview session started."""

    type: ServerMessageType = ServerMessageType.SESSION_STARTED
    data: dict[str, Any] = Field(
        default_factory=dict,
        description="Session start data",
    )


class SessionEndedMessage(ServerMessage):
    """Interview session ended."""

    type: ServerMessageType = ServerMessageType.SESSION_ENDED
    data: dict[str, Any] = Field(
        default_factory=dict,
        description="Session end data (reason, summary, etc.)",
    )


class PausedMessage(ServerMessage):
    """Interview paused."""

    type: ServerMessageType = ServerMessageType.PAUSED


class ResumedMessage(ServerMessage):
    """Interview resumed."""

    type: ServerMessageType = ServerMessageType.RESUMED


# =============================================================================
# Message Factory
# =============================================================================


def parse_client_message(data: dict) -> ClientMessage:
    """Parse raw JSON to typed client message."""
    msg_type = data.get("type")

    if msg_type == "CONNECT":
        return ConnectMessage(**data)
    elif msg_type == "READY":
        return ReadyMessage(**data)
    elif msg_type == "START":
        return StartMessage(**data)
    elif msg_type == "PAUSE":
        return PauseMessage(**data)
    elif msg_type == "RESUME":
        return ResumeMessage(**data)
    elif msg_type == "STOP":
        return StopMessage(**data)
    elif msg_type == "ANSWER":
        return AnswerMessage(**data)
    elif msg_type == "PING":
        return PingMessage(**data)
    elif msg_type == "HEARTBEAT":
        return HeartbeatMessage(**data)
    else:
        # Default to base class
        return ClientMessage(**data)
