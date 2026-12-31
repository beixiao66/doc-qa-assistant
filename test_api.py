import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import app


class TestQaApi(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_ask_rejects_empty_question(self):
        response = self.client.post("/ask", json={"question": "   "})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"detail": "问题不能为空"})

    def test_ask_rejects_missing_question(self):
        response = self.client.post("/ask", json={})

        self.assertEqual(response.status_code, 422)

    @patch("api.answer_question")
    def test_ask_returns_answer_and_source(self, mock_answer):
        mock_answer.return_value = "周末 9:00–18:00 开放。\n出处：图书馆"

        response = self.client.post(
            "/ask",
            json={"question": "图书馆周末几点开门？"},
        )

        self.assertEqual(response.status_code, 200)

        body = response.json()
        self.assertEqual(body["question"], "图书馆周末几点开门？")
        self.assertIn("9:00–18:00", body["answer"])
        self.assertEqual(body["source"], "图书馆")
        self.assertEqual(body["score"], 14)
        mock_answer.assert_called_once()

    def test_ask_returns_null_source_for_unrelated_question(self):
        response = self.client.post(
            "/ask",
            json={"question": "今天食堂中午吃什么？"},
        )

        self.assertEqual(response.status_code, 200)

        body = response.json()
        self.assertEqual(body["answer"], "资料中没有相关信息。")
        self.assertIsNone(body["source"])
        self.assertEqual(body["score"], 0)

    @patch("api.answer_question")
    def test_ask_trims_question_before_answering(self, mock_answer):
        mock_answer.return_value = "回答"

        response = self.client.post(
            "/ask",
            json={"question": "  校园网密码忘了怎么办？  "},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["question"], "校园网密码忘了怎么办？")

        called_question = mock_answer.call_args[0][0]
        self.assertEqual(called_question, "校园网密码忘了怎么办？")


if __name__ == "__main__":
    unittest.main()