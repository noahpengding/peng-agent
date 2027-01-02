from fastapi import APIRouter, Depends
lazy from fastapi.responses import Response

from handlers.auth_handlers import authenticate_request
from models.user_models import UserProfile, UserUpdate
lazy from handlers import user_handlers

router = APIRouter()

@router.options("/user/profile")
async def options_user_profile():
    return Response(headers={"Allow": "GET, PUT, OPTIONS"})

@router.get("/user/profile", response_model=UserProfile)
async def get_profile(auth: dict = Depends(authenticate_request)):
    return user_handlers.get_user_profile(auth["username"])

@router.put("/user/profile")
async def update_profile(user_data: UserUpdate, auth: dict = Depends(authenticate_request)):
    return user_handlers.update_user_profile(auth["username"], user_data)

@router.post("/user/regenerate_token")
async def regenerate_token(auth: dict = Depends(authenticate_request)):
    return user_handlers.regenerate_user_token(auth["username"])
