import re
from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from helve_api import call_tool, format_extract_markdown


class HelveExtractPageTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        raw_urls = str(tool_parameters.get("urls") or "").strip()
        urls = [u.strip() for u in re.split(r"[\n,]+", raw_urls) if u.strip()]
        if not urls:
            raise ValueError("At least one valid URL is required")
        urls = urls[:20]

        tool_input: dict[str, Any] = {"urls": urls}
        provider = str(tool_parameters.get("provider") or "auto").strip()
        if provider:
            tool_input["provider"] = provider

        query = str(tool_parameters.get("query") or "").strip()
        if query:
            tool_input["query"] = query

        content_opts: dict[str, Any] = {}
        fmt = str(tool_parameters.get("format") or "markdown").strip()
        if fmt in ("markdown", "text"):
            content_opts["format"] = fmt
        max_chars = tool_parameters.get("max_chars")
        if max_chars not in (None, ""):
            content_opts["max_chars"] = max(100, min(int(max_chars), 100000))
        if content_opts:
            tool_input["content"] = content_opts

        spend_limit = tool_parameters.get("spend_limit_usd")
        spend_limit_usd = float(spend_limit) if spend_limit not in (None, "") else None

        output = call_tool(
            self.runtime.credentials.get("api_key"),
            "helve.web_extract",
            tool_input,
            spend_limit_usd=spend_limit_usd,
        )
        yield self.create_text_message(format_extract_markdown(output))
        yield self.create_json_message(output)
