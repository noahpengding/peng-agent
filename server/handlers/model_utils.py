lazy import os

lazy import langchain_openai
lazy from langchain_huggingface import ChatHuggingFace, HuggingFacePipeline

lazy from config.config import config
lazy from handlers.model_handlers import get_reasoning_effect
lazy from handlers.operator_handlers import get_operator
lazy from services.chat_models import (
    claude_langchain,
    gemini_langchain,
    openai_completion,
    openai_response,
    openrouter_langchain,
    xai_langchain,
)
lazy from utils.log import output_log


def get_model_instance(model_name: str = "", operator_name: str = None):
    real_model_name = model_name
    if operator_name is None:
        if "/" in model_name:
            operator_name, real_model_name = model_name.split("/", 1)
        else:
            output_log(
                f"Operator not provided and not found in model name: {model_name}",
                "error",
            )
            return None

    if "/" not in model_name and operator_name:
        full_model_name = f"{operator_name}/{model_name}"
    else:
        full_model_name = model_name

    operator = get_operator(operator_name)
    base_model_ins = None
    if operator is None:
        output_log(
            f"Operator {operator_name} not found in the database.",
            "error",
        )
        raise ValueError(f"Operator {operator_name} not found.")
    if operator.runtime == "openai_response":
        base_model_ins = openai_response.CustomOpenAIResponse(
            base_url=operator.endpoint,
            api_key=operator.api_key,
            organization_id=operator.org_id,
            project_id=operator.project_id,
            model=real_model_name,
            reasoning_effect=get_reasoning_effect(full_model_name),
        )
    elif operator.runtime == "openai_completion":
        base_model_ins = openai_completion.CustomOpenAICompletion(
            base_url=operator.endpoint,
            api_key=operator.api_key,
            organization_id=operator.org_id,
            project_id=operator.project_id,
            model=real_model_name,
            reasoning_effect=get_reasoning_effect(full_model_name),
        )
    elif operator.runtime == "gemini":
        base_model_ins = gemini_langchain.CustomGemini(
            api_key=operator.api_key,
            model=real_model_name,
            reasoning_effect=get_reasoning_effect(full_model_name),
        )
    elif operator.runtime == "claude":
        base_model_ins = claude_langchain.CustomClaude(
            api_key=operator.api_key,
            model=real_model_name,
            reasoning_effect=get_reasoning_effect(full_model_name),
        )
    elif operator.runtime == "xai":
        base_model_ins = xai_langchain.CustomXAIResponse(
            base_url=operator.endpoint,
            api_key=operator.api_key,
            model=real_model_name,
            reasoning_effect=get_reasoning_effect(full_model_name),
        )
    elif operator.runtime == "openrouter":
        base_model_ins = openrouter_langchain.CustomOpenRouterCompletion(
            base_url=operator.endpoint,
            api_key=operator.api_key,
            model=real_model_name,
            reasoning_effect=get_reasoning_effect(full_model_name),
        )
    elif operator.runtime == "huggingface":
        os.environ["HUGGINGFACEHUB_API_TOKEN"] = operator.api_key
        llm = HuggingFacePipeline.from_model_id(
            model_id=real_model_name,
            task="text-generation",
            trust_remote_code=True,
            pipeline_kwargs=dict(
                max_new_tokens=config.output_max_length,
                do_sample=False,
            ),
            model_kwargs=dict(
                temperature=1.0,
                max_length=config.output_max_length,
                trust_remote_code=True,
            ),
        )
        base_model_ins = ChatHuggingFace(llm=llm)
    else:
        output_log(
            f"Cannot create model instance. Runtime {operator.runtime} not supported.",
            "error",
        )
        raise ValueError(f"Runtime {operator.runtime} not supported.")
    return base_model_ins


def get_embedding_instance(model_name: str = "", operator_name: str = None):
    real_model_name = model_name

    operator = get_operator(operator_name)
    embedding_model_ins = None
    if operator.runtime == "openai_response":
        embedding_model_ins = langchain_openai.OpenAIEmbeddings(
            base_url=operator.endpoint,
            api_key=operator.api_key,
            model=real_model_name,
        )

    return embedding_model_ins
