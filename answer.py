import os

from dotenv import load_dotenv
from openai import OpenAI

from retrieve import load_chunks, rank_chunks
from semantic_retrieve import rank_chunks_semantic


load_dotenv()

api_key = os.getenv("DASHSCOPE_API_KEY")
if not api_key:
    raise RuntimeError("没有读取到 DASHSCOPE_API_KEY，请检查 .env")

client = OpenAI(
    api_key=api_key,
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

SYSTEM_PROMPT = """你是校园服务问答助手。
只能根据【参考资料】回答问题，不能使用参考资料之外的知识。

回答时必须保留参考资料中的完整关键信息，不能只摘取其中一部分。
特别是：
1. 如果资料中出现“起始时间–结束时间”，回答必须同时写出两个时间。
2. 即使用户只问“几点开门”，只要资料同时给出了完整开放时段，也要回答完整时段。
3. 如果资料中有完整的相关句子，优先按照原句回答，不要擅自删减时间、天数或条件。

例如：
参考资料：周末 9:00–18:00 开放。
问题：周末几点开门？
正确回答：周末 9:00–18:00 开放。

回答最后单独一行标明出处，格式为：出处：标题。
如果参考资料里没有足够信息回答问题，就只回答：资料中没有相关信息。"""


def build_user_prompt(question, chunk):
    return (
        "【参考资料】\n"
        f"标题：{chunk['title']}\n"
        "内容：\n"
        f"{chunk['text']}\n\n"
        "【问题】\n"
        f"{question}"
    )

def retrieve_best_chunk(question):
    chunks = load_chunks()
    ranked = rank_chunks(question, chunks)
    return ranked[0]

def retrieve_best_chunk_semantic(question):
    ranked = rank_chunks_semantic(question)
    return ranked[0]

def retrieve_with_fallback(question):
    try:
        return retrieve_best_chunk_semantic(question)
    except Exception as error:
        print(f"语义检索失败，改用关键词检索：{error}")
        return retrieve_best_chunk(question)


def answer_question(question, retrieval=None):
    if retrieval is None:
        retrieval = retrieve_best_chunk(question)

    best_score, best_chunk = retrieval

    if best_score == 0:
        return "资料中没有相关信息。"

    response = client.chat.completions.create(
        model="qwen-plus",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(question, best_chunk)},
        ],
    )
    return response.choices[0].message.content.strip()


def main():
    print("校园服务问答助手")
    print("输入 exit 或 quit 退出。")

    while True:
        question = input("\n请输入问题：").strip()

        if question.lower() in {"exit", "quit"}:
            print("程序已退出。")
            break

        if not question:
            print("问题不能为空。")
            continue

        retrieval = retrieve_with_fallback(question)
        best_score, best_chunk = retrieval

        print(f"检索结果：{best_chunk['title']}（{best_score} 分）")
        print(f"问题：{question}")
        print(answer_question(question, retrieval))


if __name__ == "__main__":
    main()