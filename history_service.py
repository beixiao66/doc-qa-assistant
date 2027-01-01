from datetime import datetime, timezone

from database import SessionLocal
from models import Conversation, QaRecord, User

from sqlalchemy import select

def get_conversation(conversation_id: int) -> dict:
    with SessionLocal() as session:
        conversation = session.get(Conversation, conversation_id)
        if conversation is None:
            raise ValueError(f"会话 {conversation_id} 不存在")

        return {
            "id": conversation.id,
            "user_id": conversation.user_id,
            "title": conversation.title,
            "created_at": conversation.created_at,
        }


def create_conversation(user_id: int, title: str = "新对话") -> dict:
    with SessionLocal() as session:
        user = session.get(User, user_id)
        if user is None:
            raise ValueError(f"用户 {user_id} 不存在")

        conversation = Conversation(user_id=user.id, title=title)
        session.add(conversation)
        session.commit()
        session.refresh(conversation)

        return {
            "id": conversation.id,
            "user_id": conversation.user_id,
            "title": conversation.title,
            "created_at": conversation.created_at,
        }


def save_qa_record(
    conversation_id: int,
    question: str,
    answer: str | None,
    source: str | None,
    score: int,
    status: str,
    created_at: datetime | None = None,
    answered_at: datetime | None = None,
) -> dict:
    with SessionLocal() as session:
        conversation = session.get(Conversation, conversation_id)
        if conversation is None:
            raise ValueError(f"会话 {conversation_id} 不存在")

        record = QaRecord(
            conversation_id=conversation.id,
            question=question,
            answer=answer,
            source=source,
            score=score,
            status=status,
            created_at=created_at or datetime.now(timezone.utc),
            answered_at=answered_at,
        )
        session.add(record)

        try:
            session.commit()
        except Exception:
            session.rollback()
            raise

        session.refresh(record)

        return {
            "id": record.id,
            "conversation_id": record.conversation_id,
            "question": record.question,
            "answer": record.answer,
            "source": record.source,
            "score": record.score,
            "status": record.status,
            "created_at": record.created_at,
            "answered_at": record.answered_at,
        }

def list_conversations(user_id: int) -> list[dict]:
    with SessionLocal() as session:
        user = session.get(User, user_id)
        if user is None:
            raise ValueError(f"用户 {user_id} 不存在")

        conversations = session.scalars(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.created_at.desc(), Conversation.id.desc())
        ).all()

        return [
            {
                "id": conversation.id,
                "user_id": conversation.user_id,
                "title": conversation.title,
                "created_at": conversation.created_at,
            }
            for conversation in conversations
        ]


def list_records(conversation_id: int) -> list[dict]:
    with SessionLocal() as session:
        conversation = session.get(Conversation, conversation_id)
        if conversation is None:
            raise ValueError(f"会话 {conversation_id} 不存在")

        records = session.scalars(
            select(QaRecord)
            .where(QaRecord.conversation_id == conversation_id)
            .order_by(QaRecord.id.asc())
        ).all()

        return [
            {
                "id": record.id,
                "conversation_id": record.conversation_id,
                "question": record.question,
                "answer": record.answer,
                "source": record.source,
                "score": record.score,
                "status": record.status,
                "created_at": record.created_at,
                "answered_at": record.answered_at,
            }
            for record in records
        ]


def list_unresolved_records() -> list[dict]:
    with SessionLocal() as session:
        records = session.scalars(
            select(QaRecord)
            .where(QaRecord.status != "answered")
            .order_by(QaRecord.id.asc())
        ).all()

        return [
            {
                "id": record.id,
                "conversation_id": record.conversation_id,
                "username": record.conversation.user.username,
                "conversation_title": record.conversation.title,
                "question": record.question,
                "answer": record.answer,
                "source": record.source,
                "score": record.score,
                "status": record.status,
                "created_at": record.created_at,
                "answered_at": record.answered_at,
            }
            for record in records
        ]


def list_users() -> list[dict]:
    with SessionLocal() as session:
        users = session.scalars(select(User).order_by(User.id)).all()

        return [
            {
                "id": user.id,
                "username": user.username,
            }
            for user in users
        ]