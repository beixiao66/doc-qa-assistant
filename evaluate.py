from answer import answer_question
from chunk_docs import split_into_chunks
from retrieve import DOCUMENT_PATH
from semantic_retrieve import rank_chunks_semantic


EVAL_CASES = [
    {
        "question": "图书馆周末几点开门？",
        "expected_source": "图书馆",
        "required_facts": [["9:00", "9点"], ["18:00", "18点"]],
        "should_abstain": False,
    },
    {
        "question": "图书馆周一到周五几点关门？",
        "expected_source": "图书馆",
        "required_facts": [["22:00", "22点"]],
        "should_abstain": False,
    },
    {
        "question": "在学校借书可以借多久？",
        "expected_source": "图书馆",
        "required_facts": [["30"]],
        "should_abstain": False,
    },
    {
        "question": "借的书最晚多久要还？",
        "expected_source": "图书馆",
        "required_facts": [["30"]],
        "should_abstain": False,
    },
    {
        "question": "机房周末可以用吗？",
        "expected_source": "机房",
        "required_facts": [["不开放", "不可以", "不能", "不行"]],
        "should_abstain": False,
    },
    {
        "question": "机房电脑用什么账号登录？",
        "expected_source": "机房",
        "required_facts": [["校园账号", "校园帐号"]],
        "should_abstain": False,
    },
    {
        "question": "校园网密码忘了怎么办？",
        "expected_source": "校园网",
        "required_facts": [["信息门户"]],
        "should_abstain": False,
    },
    {
        "question": "学生事务办公室中午能办事吗？",
        "expected_source": "办公时间",
        "required_facts": [["12:00", "12点"], ["13:00", "13点"]],
        "should_abstain": False,
    },
    {
        "question": "图书馆可以带饮料进去吗？",
        "expected_source": "图书馆",
        "required_facts": [],
        "should_abstain": True,
    },
    {
        "question": "学校信息门户的人工服务电话是多少？",
        "expected_source": "校园网",
        "required_facts": [],
        "should_abstain": True,
    },
]


def find_missing_facts(answer_text, required_facts):
    missing = []
    for alternatives in required_facts:
        if not any(keyword in answer_text for keyword in alternatives):
            missing.append(" / ".join(alternatives))
    return missing


def evaluate():
    document_text = DOCUMENT_PATH.read_text(encoding="utf-8")
    chunks = split_into_chunks(document_text)

    retrieval_hits = 0
    answer_passes = 0

    for index, case in enumerate(EVAL_CASES, start=1):
        question = case["question"]
        expected_source = case["expected_source"]

        best_score, best_chunk = rank_chunks_semantic(question)[0]
        retrieval_hit = (
            best_score > 0 and best_chunk["title"] == expected_source
        )
        if retrieval_hit:
            retrieval_hits += 1

        answer_text = answer_question(
            question,
            retrieval=(best_score, best_chunk),
        )

        reasons = []
        if case["should_abstain"]:
            if "资料中没有相关信息" not in answer_text:
                reasons.append("应该拒答但没有拒答")
        else:
            missing = find_missing_facts(answer_text, case["required_facts"])
            if missing:
                reasons.append("缺少要点：" + "、".join(missing))
            if f"出处：{expected_source}" not in answer_text:
                reasons.append("缺少正确出处")

        passed = len(reasons) == 0
        if passed:
            answer_passes += 1

        status = "PASS" if passed else "FAIL"
        preview = answer_text.replace("\n", " ")

        print(f"[{status}] {index}. {question}")
        print(
            f"  检索：{best_chunk['title']} {best_score:.4f} 分"
            f"（{'命中' if retrieval_hit else '未命中'}）"
        )
        print(f"  回答：{preview}")
        if reasons:
            print("  原因：" + "；".join(reasons))

    total = len(EVAL_CASES)
    print("\n===== 汇总 =====")
    print(f"检索命中：{retrieval_hits}/{total}")
    print(f"回答通过：{answer_passes}/{total}")


if __name__ == "__main__":
    evaluate()