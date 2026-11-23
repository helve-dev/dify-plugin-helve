from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from helve_api import call_tool, format_transcript_markdown, wait_for_job


class HelveTranscribeAudioTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        audio_url = str(tool_parameters.get("audio_url") or "").strip()
        if not audio_url:
            raise ValueError("audio_url is required")

        tool_input: dict[str, Any] = {"audio_url": audio_url}
        provider = str(tool_parameters.get("provider") or "auto").strip()
        if provider:
            tool_input["provider"] = provider

        language = str(tool_parameters.get("language") or "").strip()
        if language:
            tool_input["language"] = language

        if tool_parameters.get("diarize") is True:
            tool_input["diarize"] = True

        spend_limit = tool_parameters.get("spend_limit_usd")
        spend_limit_usd = float(spend_limit) if spend_limit not in (None, "") else None

        api_key = self.runtime.credentials.get("api_key")
        output = call_tool(
            api_key,
            "helve.audio_transcribe",
            tool_input,
            spend_limit_usd=spend_limit_usd,
        )

        wait_flag = tool_parameters.get("wait_for_completion", True)
        inner = output.get("result") if isinstance(output.get("result"), dict) else output
        job_id = output.get("job_id") or (inner.get("job_id") if isinstance(inner, dict) else None) or (inner.get("id") if isinstance(inner, dict) else None)
        status = str(output.get("status") or (inner.get("status") if isinstance(inner, dict) else "")).lower()

        if wait_flag and job_id and status not in ("completed", "succeeded", "done"):
            max_wait = int(tool_parameters.get("max_wait_seconds") or 120)
            output = wait_for_job(api_key, str(job_id), max_wait_seconds=max_wait)

        yield self.create_text_message(format_transcript_markdown(output))
        yield self.create_json_message(output)
