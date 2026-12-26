
import asyncio
import json
import traceback

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from fastapi.security import OAuth2PasswordBearer
from fastapi.responses import StreamingResponse

from backend.dependencies import get_current_user
from backend.schemas.chat import ChatRequest

from backend.agent.engine import run_agent

from backend.services.conversation import (
    load_conversation,
    save_conversation
)


router = APIRouter(
    prefix="/api/chat",
    tags=["Genie"]
)

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/login"
)

active_users = set()


def encode_event(event):

    event_type = event["type"]

    data = json.dumps(
        event,
        ensure_ascii=False,
        default=str
    )

    return f"event: {event_type}\ndata: {data}\n\n"


@router.post("/stream")
async def chat_stream(
    request: ChatRequest,
    current_user=Depends(get_current_user),
    token: str = Depends(oauth2_scheme)
):

    user_id = current_user.id

    if user_id in active_users:
        raise HTTPException(
            status_code=409,
            detail="Another chat request is active"
        )

    active_users.add(user_id)

    async def generate():

        try:

            conversation_id, version, history = (
                await asyncio.to_thread(
                    load_conversation,
                    user_id,
                    request.conversation_id
                )
            )

            yield encode_event({
                "type": "conversation",
                "conversation_id": conversation_id
            })

            async for event in run_agent(
                request.message,
                history,
                token
            ):

                yield encode_event(event)

            await asyncio.to_thread(
                save_conversation,
                user_id,
                conversation_id,
                version,
                history
            )

            yield encode_event({
                "type": "done"
            })

        except HTTPException as exc:

            traceback.print_exc()

            yield encode_event({
                "type": "error",
                "message": str(exc.detail)
            })

        except Exception:

            traceback.print_exc()

            yield encode_event({
                "type": "error",
                "message": (
                    "Genie encountered an error. "
                    "Check your cart or order before retrying."
                )
            })

        finally:

            active_users.discard(user_id)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )
