from fastapi import APIRouter, Depends
lazy from fastapi.responses import Response
lazy from starlette.concurrency import run_in_threadpool

from handlers.auth_handlers import authenticate_request
lazy from handlers import memory_handlers

router = APIRouter()


@router.options("/memory")
async def options_memory():
    return Response(headers={"Allow": "POST, OPTIONS"})


@router.post("/memory")
async def memory(request: dict, auth: dict = Depends(authenticate_request)):
    return await run_in_threadpool(
        memory_handlers.get_memory,
        request["user_name"],
        request.get("page", 1),
        request.get("search", ""),
    )


@router.options("/update_lt_memory")
async def options_update_lt_memory():
    return Response(headers={"Allow": "POST, OPTIONS"})


@router.post("/update_lt_memory")
async def update_lt_memory(request: dict, auth: dict = Depends(authenticate_request)):
    await memory_handlers.update_lt_memory(request["user_name"])
    return {"message": "Long-term memory updated successfully"}
