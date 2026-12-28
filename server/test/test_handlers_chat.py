import unittest
from unittest.mock import AsyncMock, MagicMock, patch
lazy import json

lazy from handlers.chat_handlers import (
    _generate_prompt_params,
    chat_completions_handler,
    chat_handler,
)
lazy from models.chat_config import ChatConfig


class TestChatHandlers(unittest.IsolatedAsyncioTestCase):
    @patch('handlers.chat_handlers.prompt_generator')
    def test_generate_prompt_params(self, mock_prompt_gen):
        mock_mysql = MagicMock()
        mock_mysql.create_record.return_value = {"id": 123}
        mock_prompt_gen.system_prompt.return_value = [{"role": "system", "content": "sys"}]
        mock_prompt_gen.add_short_term_memory_to_prompt.return_value = []
        mock_prompt_gen.add_image_to_prompt.return_value = []
        mock_prompt_gen.add_knowledge_base_to_prompt.return_value = []
        mock_prompt_gen.add_previous_conversation_to_prompt.return_value = []
        mock_prompt_gen.add_human_message_to_prompt.return_value = [{"role": "user", "content": "hi"}]

        chat_config = ChatConfig(
            operator="op", base_model="model", tools_name=["web_search"], ip_address="129.153.54.150"
        )
        
        prompt, chat_id = _generate_prompt_params(
            "user", "hi", "kb", [], chat_config, mock_mysql
        )
        
        self.assertEqual(chat_id, 123)
        self.assertGreater(len(prompt), 0)
        mock_prompt_gen.system_prompt.assert_called_once_with(
            "user", mock_mysql, ["web_search"], "129.153.54.150"
        )
        mock_mysql.create_record.assert_called()

    @patch('handlers.chat_handlers.LLMObs.annotation_context')
    @patch('handlers.chat_handlers.MysqlConnect')
    @patch('handlers.chat_handlers.PengAgent')
    @patch('handlers.chat_handlers._generate_prompt_params')
    async def test_chat_handler(self, mock_gen_params, mock_agent_class, mock_mysql_class, mock_annotation):
        _ = mock_mysql_class.return_value
        mock_gen_params.return_value = ([{"role": "user", "content": "hi"}], 123)
        
        mock_agent = mock_agent_class.return_value
        
        # Mocking async generator
        async def mock_astream(*args, **kwargs):
            yield {"call_model": {"messages": {"type": "text", "text": "hello"}}}
            
        mock_agent.astream.side_effect = mock_astream
        
        chat_config = ChatConfig(operator="op", base_model="model", tools_name=[])
        
        results = []
        async for chunk in chat_handler("user", "hi", "kb", [], chat_config):
            results.append(json.loads(chunk))
            
        self.assertTrue(any("Agent Created" in str(r.get("chunk")) for r in results))
        self.assertTrue(any("hello" in str(r.get("chunk")) for r in results))
        self.assertTrue(any(r.get("done") is True for r in results))
        self.assertEqual(
            mock_annotation.call_args.kwargs["tags"]["feedback_join_key"], "chat:user:123"
        )

    @patch('handlers.chat_handlers.LLMObs.annotation_context')
    @patch('handlers.chat_handlers.MysqlConnect')
    @patch('handlers.chat_handlers.PengAgent')
    @patch('handlers.chat_handlers._generate_prompt_params')
    async def test_completion_feedback_join_key(
        self, mock_gen_params, mock_agent_class, mock_mysql_class, mock_annotation
    ):
        mock_gen_params.return_value = ([], 123)
        mock_agent_class.return_value.ainvoke = AsyncMock(return_value={"messages": []})

        await chat_completions_handler(
            "user", "hi", "", [], ChatConfig(operator="op", base_model="model", tools_name=[])
        )

        self.assertEqual(
            mock_annotation.call_args.kwargs["tags"]["feedback_join_key"], "chat:user:123"
        )

if __name__ == '__main__':
    unittest.main()
