import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import app

from datetime import datetime, timezone


class TestQaApi(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_ask_rejects_empty_question(self):
        response = self.client.post(
            "/ask",
            json={"question": "   ", "conversation_id": 1},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"detail": "问题不能为空"})

    def test_ask_rejects_missing_question(self):
        response = self.client.post("/ask", json={"conversation_id": 1})

        self.assertEqual(response.status_code, 422)

    def test_ask_rejects_missing_conversation_id(self):
        response = self.client.post(
            "/ask",
            json={"question": "图书馆周末几点开门？"},
        )

        self.assertEqual(response.status_code, 422)

    @patch("api.save_qa_record")
    @patch("api.get_conversation")
    @patch("api.answer_question")
    @patch("api.retrieve_with_fallback")
    def test_ask_returns_answer_and_source(
            self,
            mock_retrieve,
            mock_answer,
            mock_get_conversation,
            mock_save_record,
    ):
        mock_retrieve.return_value = (
            0.8130,
            {
                "title": "图书馆",
                "text": "周末 9:00–18:00 开放。",
            },
        )
        mock_answer.return_value = "周末 9:00–18:00 开放。\n出处：图书馆"
        mock_get_conversation.return_value = {"id": 1}
        mock_save_record.return_value = {"id": 99}

        response = self.client.post(
            "/ask",
            json={
                "question": "图书馆周末几点开门？",
                "conversation_id": 1,
            },
        )

        self.assertEqual(response.status_code, 200)

        body = response.json()
        self.assertEqual(body["record_id"], 99)
        self.assertEqual(body["conversation_id"], 1)
        self.assertEqual(body["question"], "图书馆周末几点开门？")
        self.assertIn("9:00–18:00", body["answer"])
        self.assertEqual(body["source"], "图书馆")
        self.assertEqual(body["score"], 0.813)
        self.assertEqual(body["status"], "answered")
        mock_answer.assert_called_once()
        mock_retrieve.assert_called_once_with("图书馆周末几点开门？")

        saved = mock_save_record.call_args.kwargs
        self.assertEqual(saved["status"], "answered")
        self.assertEqual(saved["source"], "图书馆")
        self.assertEqual(saved["score"], 0.813)
        self.assertIsNotNone(saved["answered_at"])

    @patch("api.save_qa_record")
    @patch("api.get_conversation")
    @patch("api.retrieve_with_fallback")
    def test_ask_saves_no_match_record(
            self,
            mock_retrieve,
            mock_get_conversation,
            mock_save_record,
    ):
        mock_retrieve.return_value = (
            0.0,
            {
                "title": "图书馆",
                "text": "周末 9:00–18:00 开放。",
            },
        )
        mock_get_conversation.return_value = {"id": 1}
        mock_save_record.return_value = {"id": 100}

        response = self.client.post(
            "/ask",
            json={
                "question": "今天食堂中午吃什么？",
                "conversation_id": 1,
            },
        )

        self.assertEqual(response.status_code, 200)

        body = response.json()
        self.assertEqual(body["answer"], "资料中没有相关信息。")
        self.assertIsNone(body["source"])
        self.assertEqual(body["score"], 0)
        self.assertEqual(body["status"], "no_match")
        mock_retrieve.assert_called_once_with("今天食堂中午吃什么？")

        saved = mock_save_record.call_args.kwargs
        self.assertEqual(saved["status"], "no_match")
        self.assertEqual(saved["answer"], "资料中没有相关信息。")
        self.assertIsNone(saved["source"])
        self.assertEqual(saved["score"], 0)
        self.assertIsNotNone(saved["answered_at"])

    @patch("api.save_qa_record")
    @patch("api.get_conversation")
    @patch("api.answer_question")
    @patch("api.retrieve_with_fallback")
    def test_ask_trims_question_before_answering(
            self,
            mock_retrieve,
            mock_answer,
            mock_get_conversation,
            mock_save_record,
    ):
        mock_retrieve.return_value = (
            0.8061,
            {
                "title": "校园网",
                "text": "可通过学校信息门户重置密码。",
            },
        )
        mock_answer.return_value = "回答"
        mock_get_conversation.return_value = {"id": 1}
        mock_save_record.return_value = {"id": 101}

        response = self.client.post(
            "/ask",
            json={
                "question": "  校园网密码忘了怎么办？  ",
                "conversation_id": 1,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["question"],
            "校园网密码忘了怎么办？",
        )

        called_question = mock_answer.call_args[0][0]
        self.assertEqual(called_question, "校园网密码忘了怎么办？")
        mock_retrieve.assert_called_once_with("校园网密码忘了怎么办？")

        saved = mock_save_record.call_args.kwargs
        self.assertEqual(saved["question"], "校园网密码忘了怎么办？")

    @patch("api.answer_question")
    @patch("api.get_conversation")
    def test_ask_rejects_unknown_conversation(
        self,
        mock_get_conversation,
        mock_answer,
    ):
        mock_get_conversation.side_effect = ValueError("会话 999 不存在")

        response = self.client.post(
            "/ask",
            json={
                "question": "图书馆周末几点开门？",
                "conversation_id": 999,
            },
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "会话 999 不存在"})
        mock_answer.assert_not_called()

    @patch("api.save_qa_record")
    @patch("api.get_conversation")
    @patch("api.answer_question", side_effect=RuntimeError("timeout"))
    @patch("api.retrieve_with_fallback")
    def test_ask_saves_error_record_when_model_fails(
        self,
        mock_retrieve,
        mock_answer,
        mock_get_conversation,
        mock_save_record,
    ):
        mock_retrieve.return_value = (
            0.8130,
            {
                "title": "图书馆",
                "text": "周末 9:00–18:00 开放。",
            },
        )
        mock_get_conversation.return_value = {"id": 1}
        mock_save_record.return_value = {"id": 102}

        response = self.client.post(
            "/ask",
            json={
                "question": "图书馆周末几点开门？",
                "conversation_id": 1,
            },
        )

        self.assertEqual(response.status_code, 502)
        self.assertEqual(
            response.json()["detail"],
            "模型服务暂时不可用，请稍后重试",
        )
        mock_answer.assert_called_once()

        saved = mock_save_record.call_args.kwargs
        self.assertEqual(saved["status"], "error")
        self.assertIsNone(saved["answer"])
        self.assertIsNone(saved["answered_at"])


    @patch("api.list_users")
    def test_list_users(self, mock_list_users):
        mock_list_users.return_value = [{"id": 1, "username": "张三"}]

        response = self.client.get("/users")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [{"id": 1, "username": "张三"}])

    @patch("api.create_conversation")
    def test_create_conversation(self, mock_create_conversation):
        mock_create_conversation.return_value = {
            "id": 5,
            "user_id": 3,
            "title": "前端测试会话",
            "created_at": datetime(2027, 1, 1, 12, 0, tzinfo=timezone.utc),
        }

        response = self.client.post(
            "/conversations",
            json={"user_id": 3, "title": "  前端测试会话  "},
        )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body["id"], 5)
        self.assertEqual(body["title"], "前端测试会话")
        mock_create_conversation.assert_called_once_with(3, "前端测试会话")

    @patch("api.create_conversation")
    def test_create_conversation_uses_default_title(
        self,
        mock_create_conversation,
    ):
        mock_create_conversation.return_value = {
            "id": 6,
            "user_id": 3,
            "title": "新对话",
            "created_at": datetime(2027, 1, 1, 12, 0, tzinfo=timezone.utc),
        }

        response = self.client.post(
            "/conversations",
            json={"user_id": 3, "title": "   "},
        )

        self.assertEqual(response.status_code, 201)
        mock_create_conversation.assert_called_once_with(3, "新对话")

    @patch("api.create_conversation")
    def test_create_conversation_rejects_unknown_user(
        self,
        mock_create_conversation,
    ):
        mock_create_conversation.side_effect = ValueError("用户 999 不存在")

        response = self.client.post(
            "/conversations",
            json={"user_id": 999, "title": "测试"},
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "用户 999 不存在"})

    @patch("api.list_conversations")
    def test_list_conversations(self, mock_list_conversations):
        mock_list_conversations.return_value = [
            {
                "id": 2,
                "user_id": 1,
                "title": "校园网问题",
                "created_at": datetime(
                    2026, 12, 31, 12, 47, tzinfo=timezone.utc
                ),
            }
        ]

        response = self.client.get("/users/1/conversations")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(len(body), 1)
        self.assertEqual(body[0]["title"], "校园网问题")
        mock_list_conversations.assert_called_once_with(1)

    @patch("api.list_conversations")
    def test_list_conversations_rejects_unknown_user(
        self,
        mock_list_conversations,
    ):
        mock_list_conversations.side_effect = ValueError("用户 999 不存在")

        response = self.client.get("/users/999/conversations")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "用户 999 不存在"})

    @patch("api.list_records")
    def test_list_records(self, mock_list_records):
        mock_list_records.return_value = [
            {
                "id": 1,
                "conversation_id": 1,
                "question": "图书馆周末几点开门？",
                "answer": "周末 9:00–18:00 开放。\n出处：图书馆",
                "source": "图书馆",
                "score": 14,
                "status": "answered",
                "created_at": datetime(
                    2026, 12, 31, 12, 47, tzinfo=timezone.utc
                ),
                "answered_at": datetime(
                    2026, 12, 31, 12, 47, 2, tzinfo=timezone.utc
                ),
            }
        ]

        response = self.client.get("/conversations/1/records")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(len(body), 1)
        self.assertEqual(body[0]["status"], "answered")
        self.assertEqual(body[0]["source"], "图书馆")
        mock_list_records.assert_called_once_with(1)

    @patch("api.list_records")
    def test_list_records_rejects_unknown_conversation(
        self,
        mock_list_records,
    ):
        mock_list_records.side_effect = ValueError("会话 999 不存在")

        response = self.client.get("/conversations/999/records")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "会话 999 不存在"})

    @patch("api.list_unresolved_records")
    def test_admin_unresolved(self, mock_list_unresolved):
        mock_list_unresolved.return_value = [
            {
                "id": 2,
                "conversation_id": 1,
                "username": "张三",
                "conversation_title": "图书馆和机房咨询",
                "question": "图书馆可以带饮料进去吗？",
                "answer": "资料中没有相关信息。",
                "source": "图书馆",
                "score": 13,
                "status": "insufficient_info",
                "created_at": datetime(
                    2026, 12, 31, 12, 47, tzinfo=timezone.utc
                ),
                "answered_at": datetime(
                    2026, 12, 31, 12, 47, 1, tzinfo=timezone.utc
                ),
            }
        ]

        response = self.client.get("/admin/unresolved")

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(len(body), 1)
        self.assertEqual(body[0]["username"], "张三")
        self.assertEqual(body[0]["status"], "insufficient_info")
        mock_list_unresolved.assert_called_once()

    def test_admin_page(self):
        response = self.client.get("/admin")

        self.assertEqual(response.status_code, 200)
        self.assertIn("未解决问题管理台", response.text)

    @patch("api.save_qa_record")
    @patch("api.get_conversation")
    @patch(
        "api.retrieve_with_fallback",
        side_effect=RuntimeError("检索不可用"),
    )
    def test_ask_saves_error_record_when_retrieval_fails(
        self,
        mock_retrieve,
        mock_get_conversation,
        mock_save_record,
    ):
        mock_get_conversation.return_value = {"id": 1}
        mock_save_record.return_value = {"id": 103}

        response = self.client.post(
            "/ask",
            json={
                "question": "图书馆周末几点开门？",
                "conversation_id": 1,
            },
        )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(),
            {"detail": "检索服务暂时不可用，请稍后重试"},
        )

        saved = mock_save_record.call_args.kwargs
        self.assertEqual(saved["status"], "error")
        self.assertIsNone(saved["answer"])
        self.assertIsNone(saved["source"])
        self.assertEqual(saved["score"], 0)
        self.assertIsNone(saved["answered_at"])

if __name__ == "__main__":
    unittest.main()