import os

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

database_url = os.getenv("DATABASE_URL")
if not database_url:
    raise RuntimeError("没有读取到 DATABASE_URL，请检查 .env")

engine = create_engine(database_url)

with engine.connect() as connection:
    version = connection.execute(text("SELECT version()")).scalar_one()
    user_count = connection.execute(text("SELECT COUNT(*) FROM users")).scalar_one()
    record_count = connection.execute(text("SELECT COUNT(*) FROM qa_records")).scalar_one()

print(version)
print(f"users: {user_count}")
print(f"qa_records: {record_count}")