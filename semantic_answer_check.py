from answer import answer_question, retrieve_best_chunk_semantic
from evaluate import EVAL_CASES


TEST_CASES = [
    EVAL_CASES[3],
    EVAL_CASES[8],
    EVAL_CASES[9],
    {
        "question": "如何修改校园卡密码？",
        "should_abstain": True,
    },
]


def main():
    for case in TEST_CASES:
        question = case["question"]
        best_score, best_chunk = retrieve_best_chunk_semantic(question)

        answer = answer_question(
            question,
            retrieval=(best_score, best_chunk),
        )

        print(f"问题：{question}")
        print(
            f"检索：{best_chunk['title']} "
            f"（{best_score:.4f}）"
        )
        print(f"回答：{answer}")

        should_abstain = case["should_abstain"]
        has_no_info = "资料中没有相关信息" in answer

        if should_abstain and has_no_info:
            print("结果：正确拒答")
        elif should_abstain and not has_no_info:
            print("结果：错误回答，应该拒答")
        else:
            print("结果：这是一个有资料的问题")

        print("-" * 50)


if __name__ == "__main__":
    main()