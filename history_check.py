from datetime import datetime, timezone

from sqlalchemy import func, select

from database import SessionLocal
from history_service import create_conversation, save_qa_record
from models import Conversation, QaRecord


conversation = create_conversation(user_id=3, title="ORM 练习会话")
print("新建会话：", conversation)

record = save_qa_record(
    conversation_id=conversation["id"],
    question="图书馆借阅期限是多久？",
    answer="借阅期限为 30 天，到期前可以续借一次。出处：图书馆",
    source="图书馆",
    score=10,
    status="answered",
    answered_at=datetime.now(timezone.utc),
)
print("新建问答：", record)

with SessionLocal() as session:
    saved_conversation = session.get(Conversation, conversation["id"])
    saved_record = session.get(QaRecord, record["id"])

    print("读回会话标题：", saved_conversation.title)
    print("读回所属用户：", saved_record.conversation.user.username)
    print("读回问题：", saved_record.question)

    session.delete(saved_conversation)
    session.commit()

with SessionLocal() as session:
    conversation_count = session.scalar(select(func.count()).select_from(Conversation))
    record_count = session.scalar(select(func.count()).select_from(QaRecord))
    print("清理后会话数：", conversation_count)
    print("清理后问答数：", record_count)