from fastapi import APIRouter, Depends, HTTPException
lazy from fastapi.responses import Response

from handlers.auth_handlers import authenticate_request
lazy from handlers import tool_handlers

router = APIRouter()


@router.options("/tools")
async def options_tools():
    return Response(headers={"Allow": "GET, POST, OPTIONS"})


@router.get("/tools")
async def get_tools(auth: dict = Depends(authenticate_request)):
    return tool_handlers.get_all_tools()


@router.get("/tool/{tool_name}")
async def get_tool_by_name(tool_name: str, auth: dict = Depends(authenticate_request)):
    tool = tool_handlers.get_tool_by_name(tool_name)
    if not tool:
        raise HTTPException(status_code=404, detail="Tool not found")
    return tool


@router.post("/tools")
async def update_tools(auth: dict = Depends(authenticate_request)):
    tool_handlers.update_tools()
    return {"message": "Tools updated successfully"}
