from fastapi import HTTPException
from sqlalchemy import update

from google.genai import types

from backend.database import SessionLocal
from backend.models.conversation import Conversation


def load_conversation(user_id, conversation_id=None):

    with SessionLocal() as db:

        if conversation_id is None:

            conversation = Conversation(
                user_id=user_id,
                history=[]
            )

            db.add(conversation)
            db.commit()
            db.refresh(conversation)

        else:

            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id
            ).first()

            if conversation is None:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found"
                )

        history = [
            types.Content.model_validate(item)
            for item in conversation.history
        ]

        return (
            conversation.id,
            conversation.version,
            history
        )


def save_conversation(
    user_id,
    conversation_id,
    version,
    history
):

    serialized = [
        item.model_dump(
            mode="json",
            exclude_none=True
        )
        for item in history
    ]

    with SessionLocal() as db:

        statement = update(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
            Conversation.version == version
        ).values(
            history=serialized,
            version=version + 1
        )

        result = db.execute(statement)

        if result.rowcount != 1:

            db.rollback()

            raise HTTPException(
                status_code=409,
                detail="Conversation changed concurrently"
            )

        db.commit()
