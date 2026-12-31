from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from answer import answer_question, retrieve_best_chunk


app = FastAPI(title="校园服务问答助手")


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    question: str
    answer: str
    source: str | None
    score: int


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    question = request.question.strip()

    if not question:
        raise HTTPException(status_code=400, detail="问题不能为空")

    retrieval = retrieve_best_chunk(question)
    best_score, best_chunk = retrieval
    answer = answer_question(question, retrieval)

    return AskResponse(
        question=question,
        answer=answer,
        source=best_chunk["title"] if best_score > 0 else None,
        score=best_score,
    )