lazy import json
lazy import random
lazy from typing import AsyncIterator, List

lazy from ddtrace.llmobs import LLMObs
lazy from fastapi.responses import JSONResponse, StreamingResponse
lazy from langchain_core.messages import AIMessage

lazy from handlers.rag_handlers import index_text
lazy from models.chat_config import ChatConfig
lazy from services import prompt_generator
lazy from services.peng_agent import AgentState, PengAgent
lazy from utils.log import output_log
lazy from utils.mysql_connect import MysqlConnect


def _generate_prompt_params(
    user_name: str, message: str, knowledge_base: str, image: List[str],  chat_config: ChatConfig, mysql_conn: MysqlConnect
):
    

    prompt = []
    output_log(f"Generated Prompt: {prompt}", "DEBUG")

    if not chat_config.temp_chat:
        prompt += prompt_generator.system_prompt(user_name, mysql_conn, chat_config.tools_name, chat_config.ip_address)
        prompt += prompt_generator.add_knowledge_base_to_prompt(knowledge_base, message)
        prompt += prompt_generator.add_previous_conversation_to_prompt(message)

        chat = mysql_conn.create_record(
            table="chat",
            data={
                "user_name": user_name,
                "type": "chat",
                "base_model": chat_config.base_model,
                "knowledge_base": knowledge_base,
                "human_input": message[:4096],
            }
        )

        chat_id = chat["id"]
        mysql_conn.create_record(
            table="user_input",
            data={
                "chat_id": chat_id,
                "input_content": message[:4096],
                "input_type": "chat",
                "input_location": "|".join(image) if image and not image[0].startswith("data:image") else "",
            }
        )
    else:
        chat_id = f"temp_chat_{user_name}_{random.randint(1000, 9999)}"

    prompt += prompt_generator.add_short_term_memory_to_prompt(chat_config.short_term_memory, mysql_conn, chat_config.base_model, user_name)
    prompt += prompt_generator.add_image_to_prompt(chat_config.base_model, image, user_name=user_name)
    prompt += prompt_generator.add_human_message_to_prompt(message)
    return prompt, chat_id


async def chat_handler(
    user_name: str, message: str, knowledge_base: str, image: List[str], chat_config: ChatConfig
) -> AsyncIterator[str]:
    output_log(
        f"Streaming chat for User: {user_name}, Message: {message}, Knowedge_Base: {knowledge_base}, Image: {image}, Config: {chat_config}",
        "debug",
    )

    mysql = MysqlConnect()
    prompt, chat_id = _generate_prompt_params(user_name, message, knowledge_base, image, chat_config, mysql)

    agent = PengAgent(
        user_name,
        chat_config.operator,
        chat_config.base_model,
        chat_config.tools_name,
    )
    yield (
        json.dumps({"chunk": "Agent Created\n", "type": "output_text", "done": False})
        + "\n"
    )

    full_response = ""
    pre_chunk_type = ""
    try:
        with LLMObs.annotation_context(tags={
            "feature": "chat_streaming",
            "temp_chat": chat_config.temp_chat,
            "feedback_join_key": f"chat:{user_name}:{chat_id}",
        }):
            async for chunk in agent.astream(AgentState(messages=prompt)):
                output_log(f"Received chunk: {chunk}", "DEBUG")
                if chunk:
                    if "call_model" in chunk and "messages" in chunk["call_model"]:
                        message = chunk["call_model"]["messages"]
                        if message["type"] == "text":
                            chunk_content = message["text"]
                            chunk_type = "output_text"
                        elif message["type"] == "reasoning":
                            chunk_content = message["reasoning"]
                            chunk_type = "reasoning_summary"
                        # Tool call from chat model
                        elif message["type"] == "tool_call":
                            chunk_content = (
                                f"Tool Call: {message['name']} with args {message['args']}"
                            )
                            chunk_type = "tool_calls"
                            _save_chat_response(
                                chat_id,
                                chunk_type,
                                chunk_content,
                                mysql_conn=mysql,
                                temp_chat=chat_config.temp_chat,
                                call_id=message["id"],
                                tool_name=message["name"],
                                tool_args=str(message["args"]),
                            )
                    # Tool message after execution the tool
                    elif "call_tools" in chunk and "messages" in chunk["call_tools"]:
                        chunk_content = chunk["call_tools"]["messages"]
                        if isinstance(chunk_content, list):
                            tool_call_id = chunk_content[0].tool_call_id
                            chunk_content = chunk_content[0].content
                        else:
                            tool_call_id = chunk_content.tool_call_id
                            chunk_content = chunk_content.content
                        if isinstance(chunk_content, list):
                            chunk_content = "".join(
                                [part for part in chunk_content if isinstance(part, str)]
                            )
                        chunk_type = "tool_output"
                        # Do not save the tool output to database if the content is image binary data
                        is_binary_image_data = isinstance(chunk_content, (bytes, bytearray)) or (
                            isinstance(chunk_content, str)
                            and chunk_content.startswith(("b'", 'b"'))
                        )
                        if not is_binary_image_data:
                            _save_chat_response(
                                chat_id,
                                chunk_type,
                                chunk_content,
                                mysql_conn=mysql,
                                temp_chat=chat_config.temp_chat,
                                call_id=tool_call_id,
                                user_name=user_name,
                            )
                    else:
                        chunk_content = ""
                        chunk_type = ""
                    if pre_chunk_type == "" or pre_chunk_type != chunk_type:
                        if pre_chunk_type in ["output_text", "reasoning_summary"] and full_response != "":
                            _save_chat_response(
                                chat_id,
                                pre_chunk_type,
                                full_response,
                                mysql_conn=mysql,
                                temp_chat=chat_config.temp_chat,
                                user_name=user_name,
                            )
                        pre_chunk_type = chunk_type
                        full_response = ""
                    if isinstance(chunk_content, str):
                        yield (
                            json.dumps(
                                {"chunk": chunk_content, "type": chunk_type, "done": False}
                            )
                            + "\n"
                        )
                        full_response += chunk_content
    except Exception as e:
        output_log(f"Error during streaming: {e}", "error")
        yield (
            json.dumps(
                {"chunk": f"Error: {str(e)}", "type": "output_text", "done": False}
            )
            + "\n"
        )
    finally:
        if pre_chunk_type in ["output_text", "reasoning_summary"] and full_response != "":
            _save_chat_response(
                chat_id,
                pre_chunk_type,
                full_response,
                mysql_conn=mysql,
                temp_chat=chat_config.temp_chat,
                user_name=user_name,
            )
        mysql.close()
        yield json.dumps({"chunk": f"{chat_id}", "done": True}) + "\n"

def _save_chat_response(chat_id: int, message_type: str, content: str, mysql_conn: MysqlConnect = None, temp_chat: bool = False, **kwargs):
    if temp_chat:
        return
    mysql = mysql_conn
    if message_type == "output_text":
        mysql.create_record(
            table="ai_response",
            data={
                "chat_id": chat_id,
                "ai_response": content[:10240],
            }
        )
    elif message_type == "reasoning_summary":
        mysql.create_record(
            table="ai_reasoning",
            data={
                "chat_id": chat_id,
                "reasoning_process": content[:10240],
            }
        )
    elif message_type == "tool_calls":
        mysql.create_record(
            table="tool_call",
            data={
                "chat_id": chat_id,
                "call_id": kwargs.get("call_id", ""),
                "tools_name": kwargs.get("tool_name", ""),
                "tools_argument": kwargs.get("tool_args", ""),
                "problem": content,
            }
        )
    elif message_type == "tool_output":
        mysql.create_record(
            table="tool_output",
            data={
                "chat_id": chat_id,
                "call_id": kwargs.get("call_id", ""),
                "output_content": content[:10240],
            }
        )
        index_text(kwargs.get("user_name", "temp"), content, "history")

def create_streaming_response(
    user_name: str, message: str, knowledge_base: str, image: List[str], chat_config: ChatConfig
) -> StreamingResponse:
    return StreamingResponse(
        chat_handler(user_name, message, knowledge_base, image, chat_config),
        media_type="text/event-stream",
    )


def _invoke_message_storage(user_name, chat_id, responses, mysql: MysqlConnect, temp_chat: bool = False):
    for response in responses["messages"]:
        if not isinstance(response, AIMessage):
            continue
        if hasattr(response, "content_blocks") and response.content_blocks:
            for content_blocks in response.content_blocks:
                if content_blocks["type"] == "text":
                    _save_chat_response(
                        chat_id,
                        "output_text",
                        content_blocks["text"],
                        mysql_conn=mysql,
                        temp_chat=temp_chat,
                        user_name=user_name,
                    )
                elif content_blocks["type"] == "reasoning":
                    _save_chat_response(
                        chat_id,
                        "reasoning_summary",
                        content_blocks["reasoning"],
                        mysql_conn=mysql,
                        temp_chat=temp_chat,
                    )
                elif content_blocks["type"] == "tool_call":
                    _save_chat_response(
                        chat_id,
                        "tool_calls",
                        f"Tool Call: {content_blocks['name']} with args {content_blocks['args']}",
                        mysql_conn=mysql,
                        temp_chat=temp_chat,
                        call_id=content_blocks.get("id", ""),
                        tool_name=content_blocks.get("name", ""),
                        tool_args=str(content_blocks.get("args", "")),
                    )
                elif content_blocks["type"] == "tool_output":
                    _save_chat_response(
                        chat_id,
                        "tool_output",
                        content_blocks.get("content", ""),
                        mysql_conn=mysql,
                        temp_chat=temp_chat,
                        call_id=content_blocks.get("call_id", ""),
                        user_name=user_name,
                    )
        else:
            continue

async def chat_completions_handler(
    user_name: str, message: str, knowledge_base: str, image: List[str], chat_config: ChatConfig
):
    output_log(
        f"Chat Completion for User: {user_name}, Base: {knowledge_base}, Message: {message}, Image: {image}, Config: {chat_config}",
        "debug",
    )

    mysql = MysqlConnect()
    prompt, chat_id = _generate_prompt_params(user_name, message, knowledge_base, image, chat_config, mysql)

    agent = PengAgent(
        operater=chat_config.operator,
        model=chat_config.base_model,
        tools=chat_config.tools_name,
        user_name=user_name,
    )
    try:
        with LLMObs.annotation_context(tags={
            "feature": "chat_completions",
            "temp_chat": chat_config.temp_chat,
            "feedback_join_key": f"chat:{user_name}:{chat_id}",
        }):
            responses = await agent.ainvoke(AgentState(messages=prompt))
    except Exception as e:
        output_log(f"Error during chat completion: {e}", "error")
        return [
            AIMessage(
                content_blocks=[
                    {
                        "type": "text",
                        "text": "Error: occurred during chat completion.",
                    }
                ]
            )
        ]
    _invoke_message_storage(user_name, chat_id, responses, mysql, temp_chat=chat_config.temp_chat)
    return responses["messages"]


async def create_completion_response(
    user_name: str, message: str, knowledge_base: str, image: List[str], chat_config: ChatConfig
) -> JSONResponse:
    result = await chat_completions_handler(user_name, message, knowledge_base, image, chat_config)
    return JSONResponse(
        content=result,
        media_type="application/json",
    )


def submit_chat_feedback(chat_id: int, user_name: str, feedback: str) -> None:
    LLMObs.submit_feedback(
        label="thumbs",
        metric_type="categorical",
        value="up" if feedback == "upvote" else "down",
        submitter={"id": user_name, "type": "user"},
        feedback_join_key=f"chat:{user_name}:{chat_id}",
        assessment="pass" if feedback == "upvote" else "fail",
    )

