from fastapi import APIRouter, Depends
lazy from fastapi.responses import Response

from handlers.auth_handlers import authenticate_request
from models.rag_requests import RagRequest
lazy from handlers import rag_handlers

router = APIRouter()


@router.get("/rag")
async def rag(auth: dict = Depends(authenticate_request)):
    return rag_handlers.get_rag()


@router.post("/rag")
async def index_file_api(
    request: RagRequest, auth: dict = Depends(authenticate_request)
):
    if request.user_name == "":
        request.user_name = auth["username"]
    return await rag_handlers.index_all(
        request.user_name,
        request.file_path,
        request.type_of_file,
        request.collection_name,
    )


@router.options("/rag")
async def options_rag():
    return Response(headers={"Allow": "POST, OPTIONS, GET"})


@router.options("/collection")
async def options_collection():
    return Response(headers={"Allow": "OPTIONS, GET"})

@router.get("/collection")
async def get_collections(auth: dict = Depends(authenticate_request)):
    return rag_handlers.get_collections()