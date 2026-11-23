from __future__ import annotations

import json
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Minimal dify_plugin stubs so unit tests run cleanly without starting the plugin daemon.
dify_mod = types.ModuleType("dify_plugin")
errors_mod = types.ModuleType("dify_plugin.errors")
errors_tool_mod = types.ModuleType("dify_plugin.errors.tool")
entities_mod = types.ModuleType("dify_plugin.entities")
entities_tool_mod = types.ModuleType("dify_plugin.entities.tool")


class _ToolProviderCredentialValidationError(Exception):
    pass


class _ToolProvider:
    pass


class _ToolInvokeMessage(dict):
    pass


class _Tool:
    def __init__(self, api_key: str = "sk_live_test_123"):
        self.runtime = types.SimpleNamespace(credentials={"api_key": api_key})

    def create_text_message(self, text: str):
        return _ToolInvokeMessage(type="text", text=text)

    def create_json_message(self, payload: dict):
        return _ToolInvokeMessage(type="json", json=payload)


dify_mod.ToolProvider = _ToolProvider
dify_mod.Tool = _Tool
errors_tool_mod.ToolProviderCredentialValidationError = _ToolProviderCredentialValidationError
entities_tool_mod.ToolInvokeMessage = _ToolInvokeMessage

sys.modules.setdefault("dify_plugin", dify_mod)
sys.modules.setdefault("dify_plugin.errors", errors_mod)
sys.modules.setdefault("dify_plugin.errors.tool", errors_tool_mod)
sys.modules.setdefault("dify_plugin.entities", entities_mod)
sys.modules.setdefault("dify_plugin.entities.tool", entities_tool_mod)

import helve_api  # noqa: E402
from provider.helve import HelveProvider  # noqa: E402
from tools.call_any_tool import HelveCallAnyTool  # noqa: E402
from tools.extract_page import HelveExtractPageTool  # noqa: E402
from tools.search_web import HelveSearchWebTool  # noqa: E402
from tools.transcribe_audio import HelveTranscribeAudioTool  # noqa: E402


def _mock_response(status_code: int, payload: dict):
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = payload
    resp.text = json.dumps(payload)
    return resp


class HelvePluginTests(unittest.TestCase):
    @patch("helve_api.requests.get")
    def test_validate_credentials_zero_credit_404_succeeds(self, mock_get):
        mock_get.return_value = _mock_response(404, {"error": {"type": "not_found", "message": "job not found"}})
        provider = HelveProvider()
        provider._validate_credentials({"api_key": "sk_live_valid_key"})
        args, kwargs = mock_get.call_args
        self.assertIn("/v1/jobs/job_00000000-0000-0000-0000-000000000000", args[0])
        self.assertEqual(kwargs["headers"]["X-Helve-Client"], "dify-plugin")
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer sk_live_valid_key")

    @patch("helve_api.requests.get")
    def test_validate_credentials_401_raises(self, mock_get):
        mock_get.return_value = _mock_response(401, {"error": {"type": "unauthorized", "message": "invalid key"}})
        provider = HelveProvider()
        with self.assertRaises(_ToolProviderCredentialValidationError):
            provider._validate_credentials({"api_key": "sk_live_bad_key"})

    @patch("helve_api.requests.post")
    def test_search_web_sends_client_header_and_spend_limit(self, mock_post):
        mock_post.return_value = _mock_response(
            200,
            {
                "cost_usd": 0.003,
                "result": {
                    "provider": "fusion",
                    "results": [{"title": "Helve Docs", "url": "https://docs.helve.dev", "snippet": "330+ APIs"}],
                },
            },
        )
        tool = HelveSearchWebTool()
        msgs = list(tool._invoke({"query": "helve api", "provider": "fusion", "max_results": 5, "spend_limit_usd": 0.05}))
        self.assertEqual(len(msgs), 2)
        self.assertIn("Helve Docs", msgs[0]["text"])
        self.assertIn("$0.0030", msgs[0]["text"])
        _, kwargs = mock_post.call_args
        self.assertEqual(kwargs["headers"]["X-Helve-Client"], "dify-plugin")
        self.assertEqual(kwargs["json"]["tool_id"], "helve.web_search")
        self.assertEqual(kwargs["json"]["spend_limit_usd"], 0.05)

    @patch("helve_api.requests.post")
    def test_extract_page_splits_urls(self, mock_post):
        mock_post.return_value = _mock_response(
            200,
            {"cost_usd": 0.002, "result": {"results": [{"title": "Example", "url": "https://example.com", "content": "Hello"}]}},
        )
        tool = HelveExtractPageTool()
        msgs = list(tool._invoke({"urls": "https://example.com,\nhttps://helve.dev", "format": "markdown", "max_chars": 2000}))
        self.assertEqual(len(msgs), 2)
        _, kwargs = mock_post.call_args
        self.assertEqual(kwargs["json"]["tool_id"], "helve.web_extract")
        self.assertEqual(kwargs["json"]["input"]["urls"], ["https://example.com", "https://helve.dev"])
        self.assertEqual(kwargs["json"]["input"]["content"], {"format": "markdown", "max_chars": 2000})

    @patch("helve_api.time.sleep", return_value=None)
    @patch("helve_api.requests.get")
    @patch("helve_api.requests.post")
    def test_transcribe_audio_polls_job(self, mock_post, mock_get, _mock_sleep):
        mock_post.return_value = _mock_response(200, {"job_id": "job_1234", "status": "queued"})
        mock_get.side_effect = [
            _mock_response(200, {"id": "job_1234", "status": "running"}),
            _mock_response(200, {"id": "job_1234", "status": "completed", "cost_usd": 0.04, "result": {"text": "Hello team."}}),
        ]
        tool = HelveTranscribeAudioTool()
        msgs = list(tool._invoke({"audio_url": "https://example.com/call.mp3", "diarize": True, "wait_for_completion": True}))
        self.assertEqual(len(msgs), 2)
        self.assertIn("Hello team.", msgs[0]["text"])
        self.assertEqual(mock_get.call_count, 2)

    @patch("helve_api.requests.post")
    def test_call_any_tool_handles_402_spend_limit(self, mock_post):
        mock_post.return_value = _mock_response(
            402, {"error": {"type": "spend_limit_exceeded", "message": "Estimated cost $0.10 exceeds cap $0.01"}}
        )
        tool = HelveCallAnyTool()
        with self.assertRaises(helve_api.HelveError) as ctx:
            list(tool._invoke({"tool_id": "openrouter.chat", "input_json": '{"model":"gpt-4o-mini"}', "spend_limit_usd": 0.01}))
        self.assertIn("spend_limit_exceeded", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
