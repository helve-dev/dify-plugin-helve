from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from helve_api import call_tool, format_search_markdown


class HelveSearchWebTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        query = str(tool_parameters.get("query") or "").strip()
        if not query:
            raise ValueError("query is required")

        tool_input: dict[str, Any] = {"query": query}
        provider = str(tool_parameters.get("provider") or "auto").strip()
        if provider:
            tool_input["provider"] = provider

        max_results = tool_parameters.get("max_results")
        if max_results is not None:
            tool_input["max_results"] = max(1, min(int(max_results), 100))

        mode = str(tool_parameters.get("mode") or "").strip()
        if mode:
            tool_input["mode"] = mode

        spend_limit = tool_parameters.get("spend_limit_usd")
        spend_limit_usd = float(spend_limit) if spend_limit not in (None, "") else None

        output = call_tool(
            self.runtime.credentials.get("api_key"),
            "helve.web_search",
            tool_input,
            spend_limit_usd=spend_limit_usd,
        )
        yield self.create_text_message(format_search_markdown(output, query))
        yield self.create_json_message(output)
