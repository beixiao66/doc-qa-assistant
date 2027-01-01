from semantic_retrieve import rank_chunks_semantic


QUESTIONS = [
    "今天食堂中午吃什么？",
    "学校附近哪里有电影院？",
    "我想申请奖学金，应该找谁？",
    "天气怎么样？",
    "如何修改校园卡密码？",
]


def main():
    for question in QUESTIONS:
        ranked = rank_chunks_semantic(question)

        best_score, best_chunk = ranked[0]
        second_score, second_chunk = ranked[1]

        print(f"问题：{question}")
        print(
            f"  第一名：{best_chunk['title']} "
            f"（{best_score:.4f}）"
        )
        print(
            f"  第二名：{second_chunk['title']} "
            f"（{second_score:.4f}）"
        )
        print(
            f"  差距：{best_score - second_score:.4f}"
        )
        print()


if __name__ == "__main__":
    main()