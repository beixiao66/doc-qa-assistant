from evaluate import EVAL_CASES
from retrieve import load_chunks, rank_chunks
from semantic_retrieve import rank_chunks_semantic


def main():
    chunks = load_chunks()
    keyword_hits = 0
    semantic_hits = 0

    for case in EVAL_CASES:
        question = case["question"]
        expected = case["expected_source"]

        keyword_score, keyword_chunk = rank_chunks(question, chunks)[0]
        keyword_hit = (
            keyword_score > 0 and keyword_chunk["title"] == expected
        )
        if keyword_hit:
            keyword_hits += 1

        semantic_ranked = rank_chunks_semantic(question)
        semantic_score, semantic_chunk = semantic_ranked[0]
        second_score, second_chunk = semantic_ranked[1]

        semantic_hit = semantic_chunk["title"] == expected
        if semantic_hit:
            semantic_hits += 1

        print(f"问题：{question}")
        print(
            f"  期望：{expected}"
            f" | 关键词：{keyword_chunk['title']}"
            f"（{keyword_score} 分，{'命中' if keyword_hit else '未命中'}）"
        )
        print(
            f"  语义：{semantic_chunk['title']}（{semantic_score:.4f}）"
            f" | 第二名：{second_chunk['title']}（{second_score:.4f}）"
            f" | 差距：{semantic_score - second_score:.4f}"
            f" | {'命中' if semantic_hit else '未命中'}"
        )

    total = len(EVAL_CASES)
    print("\n===== 检索命中对比 =====")
    print(f"关键词检索：{keyword_hits}/{total}")
    print(f"语义检索：{semantic_hits}/{total}")


if __name__ == "__main__":
    main()