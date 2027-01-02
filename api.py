from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from answer import (
    answer_question,
    retrieve_with_fallback,
)
from history_service import (
    create_conversation,
    get_conversation,
    list_conversations,
    list_records,
    list_unresolved_records,
    list_users,
    save_qa_record,
)


app = FastAPI(title="校园服务问答助手")

BASE_DIR = Path(__file__).parent


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/admin", include_in_schema=False)
def admin_page():
    return FileResponse(BASE_DIR / "static" / "admin.html")

class AskRequest(BaseModel):
    question: str
    conversation_id: int


class AskResponse(BaseModel):
    record_id: int
    conversation_id: int
    question: str
    answer: str
    source: str | None
    score: float
    status: str


class ConversationCreateRequest(BaseModel):
    user_id: int
    title: str = "新对话"


class ConversationResponse(BaseModel):
    id: int
    user_id: int
    title: str
    created_at: datetime


class QaRecordResponse(BaseModel):
    id: int
    conversation_id: int
    question: str
    answer: str | None
    source: str | None
    score: float
    status: str
    created_at: datetime
    answered_at: datetime | None


class UnresolvedRecordResponse(QaRecordResponse):
    username: str
    conversation_title: str


class UserResponse(BaseModel):
    id: int
    username: str


@app.get("/health")
def health():
    return {"status": "ok"}


def determine_status(best_score: float, answer: str) -> str:
    if best_score == 0:
        return "no_match"
    if "资料中没有相关信息" in answer:
        return "insufficient_info"
    return "answered"


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    question = request.question.strip()

    if not question:
        raise HTTPException(status_code=400, detail="问题不能为空")

    try:
        get_conversation(request.conversation_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

    started_at = datetime.now(timezone.utc)

    started_at = datetime.now(timezone.utc)

    try:
        retrieval = retrieve_with_fallback(question)
    except Exception as error:
        save_qa_record(
            conversation_id=request.conversation_id,
            question=question,
            answer=None,
            source=None,
            score=0,
            status="error",
            created_at=started_at,
            answered_at=None,
        )
        raise HTTPException(
            status_code=503,
            detail="检索服务暂时不可用，请稍后重试",
        ) from error

    best_score, best_chunk = retrieval
    source = best_chunk["title"] if best_score > 0 else None

    try:
        answer = answer_question(question, retrieval)
    except Exception as error:
        save_qa_record(
            conversation_id=request.conversation_id,
            question=question,
            answer=None,
            source=source,
            score=best_score,
            status="error",
            created_at=started_at,
            answered_at=None,
        )
        raise HTTPException(
            status_code=502,
            detail="模型服务暂时不可用，请稍后重试",
        ) from error

    finished_at = datetime.now(timezone.utc)
    status = determine_status(best_score, answer)

    record = save_qa_record(
        conversation_id=request.conversation_id,
        question=question,
        answer=answer,
        source=source,
        score=best_score,
        status=status,
        created_at=started_at,
        answered_at=finished_at,
    )

    return AskResponse(
        record_id=record["id"],
        conversation_id=request.conversation_id,
        question=question,
        answer=answer,
        source=source,
        score=best_score,
        status=status,
    )


@app.post("/conversations", response_model=ConversationResponse, status_code=201)
def create_new_conversation(request: ConversationCreateRequest):
    title = request.title.strip() or "新对话"

    try:
        return create_conversation(request.user_id, title)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@app.get(
    "/users/{user_id}/conversations",
    response_model=list[ConversationResponse],
)
def get_user_conversations(user_id: int):
    try:
        return list_conversations(user_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@app.get(
    "/conversations/{conversation_id}/records",
    response_model=list[QaRecordResponse],
)
def get_conversation_records(conversation_id: int):
    try:
        return list_records(conversation_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@app.get("/admin/unresolved", response_model=list[UnresolvedRecordResponse])
def get_unresolved_records():
    return list_unresolved_records()


@app.get("/users", response_model=list[UserResponse])
def get_users():
    return list_users()