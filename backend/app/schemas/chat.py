from pydantic import BaseModel, Field
class ChatMessage(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(min_length=1, max_length=4000)
class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=12)
    hotspot_id: int | None = None
class ChatResponse(BaseModel):
    answer: str
    model: str
    hotspot_id: int | None = None
