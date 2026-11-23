import json
from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from helve_api import call_tool


class HelveCallAnyTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        tool_id = str(tool_parameters.get("tool_id") or "").strip()
        if not tool_id:
            raise ValueError("tool_id is required")

        raw_input = tool_parameters.get("input_json")
        if raw_input in (None, ""):
            parsed_input: dict[str, Any] = {}
        elif isinstance(raw_input, dict):
            parsed_input = raw_input
        else:
            try:
                loaded = json.loads(str(raw_input))
            except json.JSONDecodeError as exc:
                raise ValueError(f"input_json must be valid JSON: {exc}") from None
            if not isinstance(loaded, dict):
                raise ValueError("input_json must decode to a JSON object")
            parsed_input = loaded

        spend_limit = tool_parameters.get("spend_limit_usd")
        spend_limit_usd = float(spend_limit) if spend_limit not in (None, "") else None

        output = call_tool(
            self.runtime.credentials.get("api_key"),
            tool_id,
            parsed_input,
            spend_limit_usd=spend_limit_usd,
        )
        yield self.create_text_message(json.dumps(output, indent=2, ensure_ascii=False))
        yield self.create_json_message(output)
