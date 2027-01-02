import unittest
from unittest.mock import patch

from answer import retrieve_with_fallback


class TestRetrieveWithFallback(unittest.TestCase):
    @patch("answer.retrieve_best_chunk")
    @patch("answer.retrieve_best_chunk_semantic")
    def test_uses_semantic_when_it_succeeds(
        self,
        mock_semantic,
        mock_keyword,
    ):
        semantic_result = (0.5970, {"title": "图书馆"})
        mock_semantic.return_value = semantic_result

        result = retrieve_with_fallback("借的书最晚多久要还？")

        self.assertEqual(result, semantic_result)
        mock_semantic.assert_called_once_with("借的书最晚多久要还？")
        mock_keyword.assert_not_called()

    @patch("answer.retrieve_best_chunk")
    @patch(
        "answer.retrieve_best_chunk_semantic",
        side_effect=RuntimeError("模拟语义检索不可用"),
    )
    def test_falls_back_to_keyword_when_semantic_fails(
        self,
        mock_semantic,
        mock_keyword,
    ):
        keyword_result = (10, {"title": "图书馆"})
        mock_keyword.return_value = keyword_result

        with patch("builtins.print") as mock_print:
            result = retrieve_with_fallback("借的书最晚多久要还？")

        self.assertEqual(result, keyword_result)
        mock_semantic.assert_called_once_with("借的书最晚多久要还？")
        mock_keyword.assert_called_once_with("借的书最晚多久要还？")
        mock_print.assert_called_once_with(
            "语义检索失败，改用关键词检索：模拟语义检索不可用"
        )


if __name__ == "__main__":
    unittest.main()