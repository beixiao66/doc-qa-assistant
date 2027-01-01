import unittest
from unittest.mock import patch

from semantic_retrieve import (
    cosine_similarity,
    rank_chunks_semantic,
)


class TestCosineSimilarity(unittest.TestCase):
    def test_identical_vectors_have_similarity_one(self):
        vector = [1.0, 2.0, 3.0]

        score = cosine_similarity(vector, vector)

        self.assertAlmostEqual(score, 1.0)

    def test_orthogonal_vectors_have_similarity_zero(self):
        vector_a = [1.0, 0.0]
        vector_b = [0.0, 1.0]

        score = cosine_similarity(vector_a, vector_b)

        self.assertAlmostEqual(score, 0.0)

    def test_zero_vector_returns_zero(self):
        vector_a = [0.0, 0.0]
        vector_b = [1.0, 2.0]

        score = cosine_similarity(vector_a, vector_b)

        self.assertEqual(score, 0.0)


class TestSemanticRanking(unittest.TestCase):
    @patch("semantic_retrieve.get_chunk_vectors")
    @patch("semantic_retrieve.embed_texts")
    def test_ranks_most_similar_chunk_first(
        self,
        mock_embed_texts,
        mock_get_chunk_vectors,
    ):
        mock_embed_texts.return_value = [[1.0, 0.0]]

        mock_get_chunk_vectors.return_value = [
            (
                {"title": "图书馆", "text": "借阅期限为 30 天。"},
                [1.0, 0.0],
            ),
            (
                {"title": "机房", "text": "周末不开放。"},
                [0.0, 1.0],
            ),
        ]

        ranked = rank_chunks_semantic("借书可以借多久？")

        self.assertEqual(ranked[0][1]["title"], "图书馆")
        self.assertAlmostEqual(ranked[0][0], 1.0)
        self.assertAlmostEqual(ranked[1][0], 0.0)

    @patch("semantic_retrieve.get_chunk_vectors")
    @patch("semantic_retrieve.embed_texts")
    def test_returns_results_sorted_by_similarity(
        self,
        mock_embed_texts,
        mock_get_chunk_vectors,
    ):
        mock_embed_texts.return_value = [[0.8, 0.6]]

        mock_get_chunk_vectors.return_value = [
            (
                {"title": "机房", "text": "周末不开放。"},
                [0.0, 1.0],
            ),
            (
                {"title": "图书馆", "text": "借阅期限为 30 天。"},
                [1.0, 0.0],
            ),
        ]

        ranked = rank_chunks_semantic("借书问题")

        scores = [score for score, _ in ranked]

        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(ranked[0][1]["title"], "图书馆")