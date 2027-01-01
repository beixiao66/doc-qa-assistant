from sqlalchemy import select

from database import SessionLocal
from models import QaRecord, User


with SessionLocal() as session:
    users = session.scalars(select(User).order_by(User.id)).all()
    print("用户：")
    for user in users:
        print(f"  {user.id} | {user.username} | 会话数：{len(user.conversations)}")

    records = session.scalars(select(QaRecord).order_by(QaRecord.id)).all()
    print("问答记录：")
    for record in records:
        print(
            f"  {record.id} | {record.conversation.user.username} | "
            f"{record.question} | {record.status}"
        )