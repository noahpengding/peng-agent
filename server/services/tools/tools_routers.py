lazy from typing import List

lazy from handlers import tool_handlers
lazy from services.tools import (
    actsc_tools,
    image_tools,
    mcp_tools,
    minio_tools,
    search_tools,
    smtp_tools,
    sql_tool,
    ssh_tools,
)
lazy from utils.log import output_log


async def tools_routers(tools_name: List[str]):
    tools = []
    output_log(f"Initializing tools: {tools_name}", "DEBUG")
    for tool_name in tools_name:
        if tool_name == "tavily_search_tool":
            tools += search_tools.tavily_tools
        elif tool_name == "wikipedia_search_tool":
            tools += [search_tools.wikipedia_search_tool]
        elif tool_name == "requests_tools":
            tools += search_tools.requests_toolkit()
        elif tool_name == "email_send_tool":
            tools += [smtp_tools.email_send_tool]
        elif tool_name == "minio_tool":
            tools += minio_tools.minio_tool
        elif tool_name == "actuarial_tools":
            tools += actsc_tools.actuarial_tools
        elif tool_name.endswith("_sql"):
            tools += sql_tool.create_sql_tool(tool_name)
        elif tool_name == "code_execution":
            tools += [ssh_tools.code_execution]
        elif tool_name.endswith("_mcp"):
            tool_info = tool_handlers.get_tool_by_name(tool_name)
            tools += await mcp_tools.create_mcp_tools(
                tool_name, tool_info["url"], tool_info["headers"]
            )
        elif tool_name == "web_search":
            tools += search_tools.tavily_tools + [search_tools.wikipedia_search_tool]
        elif tool_name == "image_generation":
            tools += [image_tools.image_generation_tool]

    return tools
