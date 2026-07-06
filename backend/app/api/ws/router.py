"""
WebSocket router for interview sessions.

Endpoint: /ws/interview/{session_id}

Handles:
- Authentication (JWT validation)
- Session validation
- Connection lifecycle
- Message routing
"""

import asyncio
import json
import time
import uuid
from typing import Optional

import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status

from app.api.ws.connection_manager import ConnectionManager
from app.api.ws.event_bus import (
    EventBus,
    MessageReceivedEvent,
    UserConnectedEvent,
    UserDisconnectedEvent,
)
from app.api.ws.messages import (
    ClientMessage,
    ServerMessage,
    parse_client_message,
    ConnectedMessage,
    AckMessage,
    ErrorMessage,
)
from app.infrastructure.redis.session_store import SessionStore

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/ws", tags=["WebSocket"])


# Global instances (will be injected via dependencies)
connection_manager: Optional[ConnectionManager] = None
session_store: Optional[SessionStore] = None
event_bus: Optional[EventBus] = None


def set_websocket_dependencies(
    cm: ConnectionManager,
    ss: SessionStore,
    eb: EventBus,
) -> None:
    """Set global WebSocket dependencies."""
    global connection_manager, session_store, event_bus
    connection_manager = cm
    session_store = ss
    event_bus = eb


@router.websocket("/interview/{session_id}")
async def websocket_interview_endpoint(
    websocket: WebSocket,
    session_id: str,
):
    """
    WebSocket endpoint for interview sessions.

    Authentication:
    - Query param: token=<jwt>
    - Validates JWT token
    - Checks session existence
    - Validates session not expired

    Connection flow:
    1. Accept connection
    2. Validate JWT and session
    3. Register connection
    4. Emit UserConnected event
    5. Start message loop
    6. Handle disconnect
    """
    connection_id = str(uuid.uuid4())
    user_id: Optional[str] = None

    try:
        # ─────────────────────────────────────────────────────────────────
        # 1. Extract JWT from query params
        # ─────────────────────────────────────────────────────────────────

        query_params = dict(websocket.scope.get("query_string", b"").decode().split("&"))
        token = query_params.get("token")

        if not token:
            logger.warning(
                "WebSocket connection rejected: no token",
                session_id=session_id,
                connection_id=connection_id,
            )
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION,
                reason="Missing authentication token",
            )
            return

        # ─────────────────────────────────────────────────────────────────
        # 2. Validate JWT (mock for now - real JWT validation in Phase 7)
        # ─────────────────────────────────────────────────────────────────

        # TODO: Real JWT validation using PyJWT + public key
        # For now: mock validation
        user_id = "mock-user-id"  # Would be extracted from JWT

        if not user_id:
            logger.warning(
                "WebSocket connection rejected: invalid token",
                session_id=session_id,
                connection_id=connection_id,
            )
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION,
                reason="Invalid authentication token",
            )
            return

        # ─────────────────────────────────────────────────────────────────
        # 3. Validate session exists
        # ─────────────────────────────────────────────────────────────────

        session = await session_store.get(session_id)
        if not session:
            logger.warning(
                "WebSocket connection rejected: session not found",
                session_id=session_id,
                user_id=user_id,
                connection_id=connection_id,
            )
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION,
                reason="Session not found",
            )
            return

        # Verify user ownership
        if session.get("user_id") != user_id:
            logger.warning(
                "WebSocket connection rejected: session ownership mismatch",
                session_id=session_id,
                user_id=user_id,
                session_user_id=session.get("user_id"),
                connection_id=connection_id,
            )
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION,
                reason="Unauthorized session access",
            )
            return

        # ─────────────────────────────────────────────────────────────────
        # 4. Check session not expired (TTL)
        # ─────────────────────────────────────────────────────────────────

        if await session_store.is_stale(session_id, max_age_seconds=3600):
            logger.warning(
                "WebSocket connection rejected: session expired",
                session_id=session_id,
                user_id=user_id,
            )
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION,
                reason="Session expired",
            )
            return

        # ─────────────────────────────────────────────────────────────────
        # 5. Register connection
        # ─────────────────────────────────────────────────────────────────

        interview_id = session.get("interview_id", "unknown")

        conn_info = await connection_manager.connect(
            connection_id=connection_id,
            user_id=user_id,
            session_id=session_id,
            interview_id=interview_id,
            websocket=websocket,
        )

        # Add connection to session store
        await session_store.add_connection(session_id, connection_id)

        # ─────────────────────────────────────────────────────────────────
        # 6. Send CONNECTED message
        # ─────────────────────────────────────────────────────────────────

        connected_msg = ConnectedMessage(
            session_id=session_id,
            timestamp=time.time(),
            data={
                "connection_id": connection_id,
                "heartbeat_interval": connection_manager.heartbeat_interval,
                "connection_timeout": connection_manager.connection_timeout,
            },
        )

        await connection_manager.send_json(connection_id, connected_msg)

        # ─────────────────────────────────────────────────────────────────
        # 7. Emit UserConnected event
        # ─────────────────────────────────────────────────────────────────

        await event_bus.publish(
            UserConnectedEvent(
                user_id=user_id,
                session_id=session_id,
                connection_id=connection_id,
            )
        )

        # ─────────────────────────────────────────────────────────────────
        # 8. Message loop
        # ─────────────────────────────────────────────────────────────────

        logger.info(
            "WebSocket connection established",
            connection_id=connection_id,
            user_id=user_id,
            session_id=session_id,
            interview_id=interview_id,
        )

        while conn_info.is_active:
            try:
                # Receive message
                data = await connection_manager.receive_json(connection_id)
                if data is None:
                    break

                # Parse message
                try:
                    message = parse_client_message(data)
                except Exception as e:
                    logger.warning(
                        "Failed to parse message",
                        connection_id=connection_id,
                        error=str(e),
                    )
                    error_msg = ErrorMessage(
                        session_id=session_id,
                        timestamp=time.time(),
                        data={
                            "code": "INVALID_MESSAGE",
                            "message": "Failed to parse message",
                        },
                    )
                    await connection_manager.send_json(connection_id, error_msg)
                    continue

                # Send ACK
                ack_msg = AckMessage(
                    session_id=session_id,
                    timestamp=time.time(),
                    data={
                        "message_type": message.type.value,
                        "status": "received",
                    },
                )
                await connection_manager.send_json(connection_id, ack_msg)

                # Publish message received event
                await event_bus.publish(
                    MessageReceivedEvent(
                        session_id=session_id,
                        connection_id=connection_id,
                        message=data,
                    )
                )

                logger.debug(
                    "Message received",
                    connection_id=connection_id,
                    message_type=message.type.value,
                )

            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(
                    "Error in message loop",
                    connection_id=connection_id,
                    error=str(e),
                )
                break

    except Exception as e:
        logger.error(
            "WebSocket error",
            connection_id=connection_id,
            user_id=user_id,
            session_id=session_id,
            error=str(e),
        )

    finally:
        # ─────────────────────────────────────────────────────────────────
        # 9. Cleanup on disconnect
        # ─────────────────────────────────────────────────────────────────

        # Remove connection from manager
        await connection_manager.disconnect(connection_id)

        # Remove connection from session store
        if session_id:
            await session_store.remove_connection(session_id, connection_id)

        # Emit UserDisconnected event
        if user_id and session_id:
            await event_bus.publish(
                UserDisconnectedEvent(
                    user_id=user_id,
                    session_id=session_id,
                    connection_id=connection_id,
                )
            )

        logger.info(
            "WebSocket connection closed",
            connection_id=connection_id,
            user_id=user_id,
            session_id=session_id,
        )
