"""
app/main.py
FastAPI application factory with WebSocket realtime support.
"""
from __future__ import annotations

import asyncio
from typing import Dict, Set

import structlog
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import api_router
from app.core.config import settings
from app.core.middleware import RequestLoggingMiddleware, SecurityHeadersMiddleware

logger = structlog.get_logger()

# ── WebSocket connection manager ──────────────────────────────────────────────
class ConnectionManager:
    """Broadcast task/agent events to subscribed dashboard clients."""

    def __init__(self) -> None:
        self.active: Dict[str, Set[WebSocket]] = {}  # business_id -> sockets

    async def connect(self, websocket: WebSocket, business_id: str) -> None:
        await websocket.accept()
        self.active.setdefault(business_id, set()).add(websocket)
        logger.info("ws_connected", business_id=business_id)

    def disconnect(self, websocket: WebSocket, business_id: str) -> None:
        if business_id in self.active:
            self.active[business_id].discard(websocket)

    async def broadcast(self, business_id: str, message: dict) -> None:
        sockets = self.active.get(business_id, set()).copy()
        dead: Set[WebSocket] = set()
        for ws in sockets:
            try:
                await ws.send_json(message)
            except Exception:
                dead.add(ws)
        for ws in dead:
            self.active[business_id].discard(ws)


manager = ConnectionManager()


# ── App factory ───────────────────────────────────────────────────────────────
def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)

    # REST routes
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    # WebSocket — subscribe to live events for a business
    @app.websocket("/ws/{business_id}")
    async def websocket_endpoint(websocket: WebSocket, business_id: str):
        await manager.connect(websocket, business_id)
        try:
            while True:
                # Keep-alive ping loop; events pushed via manager.broadcast()
                await asyncio.sleep(30)
                await websocket.send_json({"type": "ping"})
        except WebSocketDisconnect:
            manager.disconnect(websocket, business_id)

    # Health check
    @app.get("/health", tags=["Health"])
    async def health():
        return {"status": "ok", "version": settings.APP_VERSION}

    @app.on_event("startup")
    async def startup():
        logger.info("virtualbiz_api_starting", version=settings.APP_VERSION)

    @app.on_event("shutdown")
    async def shutdown():
        logger.info("virtualbiz_api_shutting_down")

    return app


app = create_app()
