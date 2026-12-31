import unittest

from chunk_docs import split_into_chunks
from retrieve import find_topics, load_chunks, make_bigrams, rank_chunks


class TestSplitIntoChunks(unittest.TestCase):
    def test_splits_sections_and_keeps_last_section(self):
        document = (
            "# 校园服务\n"
            "前言\n"
            "## 图书馆\n"
            "开放时间。\n"
            "\n"
            "## 机房\n"
            "周末不开放。\n"
        )
        chunks = split_into_chunks(document)

        self.assertEqual(
            [chunk["title"] for chunk in chunks],
            ["图书馆", "机房"],
        )
        self.assertIn("开放时间", chunks[0]["text"])
        self.assertIn("周末不开放", chunks[1]["text"])

    def test_ignores_text_before_first_section(self):
        document = (
            "# 大标题\n"
            "这段前言不该进入任何块。\n"
            "## 图书馆\n"
            "开放时间。\n"
        )
        chunks = split_into_chunks(document)

        self.assertEqual(len(chunks), 1)
        self.assertNotIn("这段前言", chunks[0]["text"])

    def test_returns_empty_when_no_section_heading(self):
        document = "# 只有一级标题\n这里是正文。\n"
        self.assertEqual(split_into_chunks(document), [])


class TestRetrieval(unittest.TestCase):
    def setUp(self):
        self.chunks = load_chunks()

    def test_actual_document_has_four_sections(self):
        titles = [chunk["title"] for chunk in self.chunks]

        self.assertEqual(
            titles,
            ["图书馆", "机房", "校园网", "办公时间"],
        )

    def test_make_bigrams_splits_into_two_character_parts(self):
        self.assertEqual(
            make_bigrams("图书馆"),
            {"图书", "书馆"},
        )

    def test_find_topics_recognizes_borrowing_question(self):
        self.assertEqual(
            find_topics("借的书最晚多久要还？"),
            {"图书馆"},
        )

    def test_paraphrased_question_finds_library(self):
        ranked = rank_chunks("借的书最晚多久要还？", self.chunks)

        self.assertEqual(ranked[0][1]["title"], "图书馆")
        self.assertGreater(ranked[0][0], 0)

    def test_scores_are_sorted_from_high_to_low(self):
        ranked = rank_chunks("机房周末可以用吗？", self.chunks)
        scores = [score for score, _ in ranked]

        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_unrelated_question_scores_zero(self):
        ranked = rank_chunks("今天食堂中午吃什么？", self.chunks)

        self.assertEqual(ranked[0][0], 0)


if __name__ == "__main__":
    unittest.main()