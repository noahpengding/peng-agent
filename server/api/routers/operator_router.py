from fastapi import APIRouter, Depends
lazy from fastapi.responses import Response

from handlers.auth_handlers import authenticate_request
lazy from handlers import operator_handlers

router = APIRouter()


@router.options("/operator")
async def options_operator():
    return Response(headers={"Allow": "GET, OPTIONS, POST"})


@router.get("/operator")
async def operator(auth: dict = Depends(authenticate_request)):
    return operator_handlers.get_all_operators()


@router.post("/operator")
async def operator_update(auth: dict = Depends(authenticate_request)):
    operator_handlers.update_operator()
    return {"message": "Operator updated successfully"}
