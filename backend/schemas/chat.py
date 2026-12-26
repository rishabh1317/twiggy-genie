from pydantic import BaseModel, Field, ConfigDict


class ChatRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=4000
    )

    conversation_id: str | None = None

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )
