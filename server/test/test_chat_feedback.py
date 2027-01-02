import unittest
from unittest.mock import patch

lazy from fastapi import HTTPException
lazy from pydantic import ValidationError

from handlers import chat_handlers
lazy from api.routers.chat_router import chat_feedback
lazy from models.agent_request import ChatFeedbackRequest


class TestChatFeedback(unittest.IsolatedAsyncioTestCase):
    @patch.object(chat_handlers, "MysqlConnect")
    @patch.object(chat_handlers.LLMObs, "submit_feedback")
    async def test_submits_thumbs_without_database(self, submit_feedback, mysql):
        for feedback, value, assessment in (
            ("upvote", "up", "pass"),
            ("downvote", "down", "fail"),
        ):
            with self.subTest(feedback=feedback):
                response = await chat_feedback(
                    ChatFeedbackRequest(chat_id=123, user_name="user", feedback=feedback),
                    auth={"username": "user"},
                )
                self.assertEqual(response, {
                    "message": "Feedback updated successfully",
                    "chat_id": 123,
                    "feedback": feedback,
                })
                submit_feedback.assert_called_with(
                    label="thumbs",
                    metric_type="categorical",
                    value=value,
                    submitter={"id": "user", "type": "user"},
                    feedback_join_key="chat:user:123",
                    assessment=assessment,
                )
        mysql.assert_not_called()

    @patch.object(chat_handlers.LLMObs, "submit_feedback")
    async def test_uses_authenticated_username(self, submit_feedback):
        await chat_feedback(
            ChatFeedbackRequest(chat_id=123, feedback="upvote"),
            auth={"username": "user"},
        )
        self.assertEqual(submit_feedback.call_args.kwargs["submitter"]["id"], "user")

    @patch.object(chat_handlers.LLMObs, "submit_feedback")
    async def test_rejects_another_user(self, submit_feedback):
        with self.assertRaises(HTTPException) as raised:
            await chat_feedback(
                ChatFeedbackRequest(chat_id=123, user_name="other", feedback="upvote"),
                auth={"username": "user"},
            )
        self.assertEqual(raised.exception.status_code, 403)
        submit_feedback.assert_not_called()

    def test_requires_thumbs_vote(self):
        for feedback in ("no_response", "comment", None):
            with self.subTest(feedback=feedback):
                payload = {"chat_id": 123, "user_name": "user"}
                if feedback is not None:
                    payload["feedback"] = feedback
                with self.assertRaises(ValidationError):
                    ChatFeedbackRequest(**payload)
