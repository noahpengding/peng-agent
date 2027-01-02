import unittest
lazy import os
lazy import subprocess
lazy import sys
lazy from pathlib import Path

# Discovery imports handlers and providers in the parent process. Check first use
# in a clean interpreter so the result is independent of test order.
IMPORT_PROBE = """\
import asyncio
import sys

from api.api import app
from handlers import chat_handlers, model_utils
from services.rag.rag_builder import RagBuilder
from services.tools.tools_routers import tools_routers

deferred = {
    "services.peng_agent",
    "services.rag.qdrant_api",
    "services.redis_service",
    "services.tools.search_tools",
    "utils.minio_connection",
}
loaded = deferred.intersection(sys.modules)
loaded.update(name for name in sys.modules if name.startswith("services.chat_models."))
assert not loaded, loaded

asyncio.run(tools_routers(["web_search"]))
assert "services.tools.search_tools" in sys.modules
assert "services.tools.mcp_tools" not in sys.modules
assert "langchain_community.agent_toolkits.openapi.toolkit" not in sys.modules

tools = asyncio.run(tools_routers(["requests_tools"]))
assert tools
assert "langchain_community.agent_toolkits.openapi.toolkit" in sys.modules
"""

# Install the same LangChain instrumentation as LLMObs before LangGraph defines
# its embedding classes. No database, model request or Datadog agent is needed.
TRACED_AGENT_PROBE = """\
import sys

import ddtrace

from handlers import chat_handlers

ddtrace.patch(langchain=True)
assert "services.peng_agent" not in sys.modules
agent = chat_handlers.PengAgent("test", "openai", "test", [])
assert agent.graph is not None
"""


class TestLazyImports(unittest.TestCase):
    def run_probe(self, probe):
        result = subprocess.run(
            [sys.executable, "-c", probe],
            cwd=Path(__file__).resolve().parents[1],
            env={**os.environ, "DD_INSTRUMENTATION_TELEMETRY_ENABLED": "false"},
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_dependencies_load_on_first_use(self):
        self.run_probe(IMPORT_PROBE)

    def test_first_agent_creation_with_langchain_tracing(self):
        self.run_probe(TRACED_AGENT_PROBE)
