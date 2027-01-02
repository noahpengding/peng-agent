from typing import Optional

from pydantic import BaseModel


class ChatResponse(BaseModel):
    user_name: str
    message: str
    image: Optional[str] = None
