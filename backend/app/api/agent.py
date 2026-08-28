from __future__ import annotations

import json
import asyncio
import time
import uuid
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.agent.orchestrator_v1 import GroundedAgent
from app.agent.config import agent_settings
from app.agent.schemas import AgentQueryRequest, AgentQueryResponse
from app.dependencies import get_grounded_agent


router = APIRouter(prefix="/api/v1/agent", tags=["agent"])
_concurrency = asyncio.Semaphore(agent_settings.max_concurrent)


@router.get("/status")
async def agent_status(agent: GroundedAgent = Depends(get_grounded_agent)) -> dict:
    return agent.status()


@router.post("/query", response_model=AgentQueryResponse)
async def agent_query(payload: AgentQueryRequest, agent: GroundedAgent = Depends(get_grounded_agent)) -> AgentQueryResponse:
    try:
        if _concurrency._value <= 0:  # bounded public endpoint; no queue growth during demos
            raise HTTPException(status_code=429, detail="AGENT_BUSY")
        async with _concurrency:
            return await agent.answer(payload)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.post("/stream")
async def agent_stream(payload: AgentQueryRequest, request: Request, agent: GroundedAgent = Depends(get_grounded_agent)) -> StreamingResponse:
    request_id = str(uuid.uuid4())

    async def events() -> AsyncIterator[str]:
        yield _event("request", {"request_id": request_id})
        yield _event("status", {"message": "正在读取 HeatSafe 数据…"})
        try:
            if _concurrency._value <= 0:
                yield _event("error", {"request_id": request_id, "code": "AGENT_BUSY", "message": "Agent is busy"})
                return
            async with _concurrency:
                response = await agent.answer(payload, request_id=request_id)
            for trace in response.tool_trace:
                yield _event("tool", trace.model_dump())
            if response.evidence:
                yield _event("evidence", {"items": response.evidence})
            yield _event("status", {"message": "正在验证数据依据…"})
            # The answer is validated before any token is exposed to the client.
            words = response.answer.split(" ")
            for index, word in enumerate(words):
                if await request.is_disconnected():
                    return
                yield _event("token", {"text": word + (" " if index < len(words) - 1 else "")})
            yield _event("done", response.model_dump())
        except Exception as error:
            yield _event("error", {"request_id": request_id, "code": "AGENT_REQUEST_FAILED", "message": str(error)})

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


def _event(name: str, data: dict) -> str:
    return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
