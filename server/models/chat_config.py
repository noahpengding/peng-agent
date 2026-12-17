from typing import List

from pydantic import BaseModel, Field


class ChatConfig(BaseModel):
    operator: str = Field(default="openai")
    base_model: str = Field(default="gpt-3.5-turbo")
    tools_name: List[str] = Field(default=[])
    short_term_memory: List[int] = Field(default=[])
    ip_address: str = Field(default="")
    temp_chat: bool = Field(default=False)
