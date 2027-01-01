import math
import os
from functools import cache

from dotenv import load_dotenv
from openai import OpenAI

from retrieve import load_chunks


load_dotenv()

api_key = os.getenv("DASHSCOPE_API_KEY")
if not api_key:
    raise RuntimeError("没有读取到 DASHSCOPE_API_KEY，请检查 .env")

client = OpenAI(
    api_key=api_key,
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

EMBEDDING_MODEL = "text-embedding-v3"
EMBEDDING_DIMENSIONS = 1024


def embed_texts(texts):
    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=texts,
        dimensions=EMBEDDING_DIMENSIONS,
    )
    return [item.embedding for item in response.data]


def cosine_similarity(vector_a, vector_b):
    dot_product = sum(a * b for a, b in zip(vector_a, vector_b))
    norm_a = math.sqrt(sum(a * a for a in vector_a))
    norm_b = math.sqrt(sum(b * b for b in vector_b))

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot_product / (norm_a * norm_b)


@cache
def get_chunk_vectors():
    chunks = load_chunks()
    texts = [chunk["text"] for chunk in chunks]
    vectors = embed_texts(texts)
    return list(zip(chunks, vectors))


def rank_chunks_semantic(question):
    question_vector = embed_texts([question])[0]
    scored = []

    for chunk, chunk_vector in get_chunk_vectors():
        score = cosine_similarity(question_vector, chunk_vector)
        scored.append((score, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)
    return scored


def main():
    questions = [
        "借的书最晚多久要还？",
        "在学校借书可以借多久？",
        "图书馆周末几点开门？",
        "今天食堂中午吃什么？",
    ]

    for question in questions:
        ranked = rank_chunks_semantic(question)
        print(f"\n问题：{question}")
        for score, chunk in ranked:
            print(f"  {score:.4f}  {chunk['title']}")


if __name__ == "__main__":
    main()