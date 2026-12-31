from pathlib import Path

from chunk_docs import split_into_chunks

from functools import cache


DOCUMENT_PATH = Path(__file__).parent / "knowledge" / "campus_faq.md"

@cache
def load_chunks():
    document_text = DOCUMENT_PATH.read_text(encoding="utf-8")
    return split_into_chunks(document_text)


def make_bigrams(text):
    return {text[index:index + 2] for index in range(len(text) - 1)}

TOPIC_KEYWORDS = {
    "图书馆": ["图书馆", "借书", "借阅", "还书", "续借", "借的书"],
    "机房": ["机房", "电脑", "登录"],
    "校园网": ["校园网", "密码", "信息门户", "重置"],
    "办公时间": ["学生事务办公室", "办公", "办事", "办理"],
}

def find_topics(text):
    topics = set()

    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            topics.add(topic)

    return topics


def rank_chunks(question, chunks):
    question_bigrams = make_bigrams(question)
    question_topics = find_topics(question)
    scored = []

    for chunk in chunks:
        chunk_bigrams = make_bigrams(chunk["text"])
        chunk_topics = find_topics(chunk["text"])

        bigram_score = len(question_bigrams & chunk_bigrams)
        topic_score = len(question_topics & chunk_topics) * 10
        score = bigram_score + topic_score

        scored.append((score, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)
    return scored


def main():
    chunks = load_chunks()

    question = "借的书最晚多久要还？"
    ranked = rank_chunks(question, chunks)

    print(f"问题：{question}")
    for score, chunk in ranked:
        print(f"{score} 分：{chunk['title']}")


if __name__ == "__main__":
    main()