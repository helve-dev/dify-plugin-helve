from __future__ import annotations

import json
import time
from typing import Any

import requests

HELVE_BASE_URL = "https://helve.dev"
HELVE_CLIENT_HEADER = "dify-plugin"
DEFAULT_TIMEOUT_SECONDS = 90
VALIDATION_JOB_ID = "job_00000000-0000-0000-0000-000000000000"


class HelveError(Exception):
    """Raised when a Helve API request fails."""


def _build_headers(api_key: str) -> dict[str, str]:
    token = (api_key or "").strip()
    if not token:
        raise HelveError(
            "Helve API key is required. Get one with $1.00 free starter credit at https://helve.dev/dashboard"
        )
    headers: dict[str, str] = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Helve-Client": HELVE_CLIENT_HEADER,
        "User-Agent": "dify-plugin-helve/0.1.0",
    }
    headers["Authorization"] = f"Bearer {token}"
    return headers


def _extract_error_message(response: requests.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        text = (response.text or "").strip()
        return text[:300] if text else f"HTTP {response.status_code}"

    err = payload.get("error")
    if isinstance(err, dict):
        err_type = err.get("type") or ""
        msg = err.get("message") or ""
        if response.status_code == 402 or err_type == "spend_limit_exceeded":
            return f"Helve spend cap or balance limit reached ({err_type or '402'}): {msg}"
        if err_type and msg:
            return f"{err_type}: {msg}"
        return msg or err_type or f"HTTP {response.status_code}"
    if isinstance(err, str) and err:
        return err
    return f"HTTP {response.status_code}"


def validate_api_key(api_key: str | None, timeout: int = 15) -> None:
    """Validate a Helve API key with zero credit cost.

    GET /v1/jobs/<sentinel-uuid> authenticates the Bearer token before lookup:
    - 401/403 -> invalid API key
    - 200/404 -> valid API key (0 credits spent)
    """
    headers = _build_headers(api_key or "")
    try:
        response = requests.get(
            "https://helve.dev/v1/jobs/job_00000000-0000-0000-0000-000000000000",
            headers=headers,
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise HelveError(f"Could not reach helve.dev to validate API key: {exc}") from None

    if response.status_code in (401, 403):
        raise HelveError(
            "Invalid Helve API key. Create or copy a live key (sk_live_...) at https://helve.dev/dashboard"
        )
    if response.status_code in (200, 404):
        return
    raise HelveError(f"Unexpected response validating Helve API key: {_extract_error_message(response)}")


def call_tool(
    api_key: str | None,
    tool_id: str,
    tool_input: dict[str, Any],
    spend_limit_usd: float | None = None,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Execute any tool in the Helve catalog via POST /v1/tools/call."""
    headers = _build_headers(api_key or "")
    body: dict[str, Any] = {
        "tool_id": tool_id.strip(),
        "input": tool_input,
    }
    if spend_limit_usd is not None and spend_limit_usd > 0:
        body["spend_limit_usd"] = float(spend_limit_usd)

    try:
        response = requests.post(
            "https://helve.dev/v1/tools/call",
            headers=headers,
            json=body,
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise HelveError(f"Helve request failed for {tool_id}: {exc}") from None

    if response.status_code >= 400:
        raise HelveError(_extract_error_message(response))

    try:
        data = response.json()
    except ValueError:
        raise HelveError(f"Helve returned non-JSON response for {tool_id}") from None

    if not isinstance(data, dict):
        return {"result": data}
    return data


def get_job(api_key: str | None, job_id: str, timeout: int = 30) -> dict[str, Any]:
    """Fetch status/result of an async Helve job via GET /v1/jobs/{id}."""
    headers = _build_headers(api_key or "")
    url = f"{HELVE_BASE_URL}/v1/jobs/{job_id.strip()}"
    try:
        response = requests.get(url, headers=headers, timeout=timeout)
    except requests.RequestException as exc:
        raise HelveError(f"Helve job status check failed for {job_id}: {exc}") from None

    if response.status_code >= 400:
        raise HelveError(_extract_error_message(response))

    try:
        data = response.json()
    except ValueError:
        raise HelveError(f"Helve returned non-JSON response for job {job_id}") from None
    return data if isinstance(data, dict) else {"result": data}


def wait_for_job(
    api_key: str | None,
    job_id: str,
    max_wait_seconds: int = 120,
    poll_interval_seconds: float = 3.0,
) -> dict[str, Any]:
    """Poll a durable Helve job until it completes, fails, or hits max_wait_seconds."""
    deadline = time.monotonic() + max(5, min(int(max_wait_seconds), 270))
    latest: dict[str, Any] = {}
    while True:
        latest = get_job(api_key, job_id)
        status = str(latest.get("status") or latest.get("result", {}).get("status") or "").lower()
        if status in ("completed", "succeeded", "done"):
            return latest
        if status in ("failed", "cancelled", "canceled", "error"):
            err = latest.get("error") or latest.get("message") or f"Job {job_id} ended with status '{status}'"
            raise HelveError(str(err))
        if time.monotonic() >= deadline:
            return latest
        time.sleep(poll_interval_seconds)


def _format_cost(payload: dict[str, Any]) -> str:
    cost = payload.get("cost_usd")
    if cost is None and isinstance(payload.get("billing"), dict):
        cost = payload["billing"].get("cost_usd")
    if isinstance(cost, (int, float)):
        return f"${cost:.4f}"
    return ""


def format_search_markdown(payload: dict[str, Any], query: str) -> str:
    inner = payload.get("result") if isinstance(payload.get("result"), dict) else payload
    results = inner.get("results") if isinstance(inner, dict) else None
    if not isinstance(results, list):
        return json.dumps(payload, indent=2, ensure_ascii=False)

    provider = inner.get("provider") or payload.get("provider") or "auto"
    cost_str = _format_cost(payload)
    header = f"### Helve Web Search: `{query}` ({len(results)} results via `{provider}`"
    header += f", cost {cost_str})" if cost_str else ")"

    lines = [header, ""]
    for idx, item in enumerate(results, start=1):
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or item.get("url") or f"Result {idx}").strip()
        url = str(item.get("url") or "").strip()
        snippet = str(item.get("snippet") or item.get("text") or item.get("description") or "").strip()
        if len(snippet) > 400:
            snippet = snippet[:397] + "..."
        if url:
            lines.append(f"{idx}. **[{title}]({url})**")
        else:
            lines.append(f"{idx}. **{title}**")
        if snippet:
            lines.append(f"   {snippet}")
    return "\n".join(lines)


def format_extract_markdown(payload: dict[str, Any]) -> str:
    inner = payload.get("result") if isinstance(payload.get("result"), dict) else payload
    pages = inner.get("results") or inner.get("pages") if isinstance(inner, dict) else None
    if not isinstance(pages, list):
        return json.dumps(payload, indent=2, ensure_ascii=False)

    cost_str = _format_cost(payload)
    lines = [f"### Helve Page Extraction ({len(pages)} page(s)" + (f", cost {cost_str})" if cost_str else ")"), ""]
    for page in pages:
        if not isinstance(page, dict):
            continue
        url = str(page.get("url") or "").strip()
        title = str(page.get("title") or url or "Page").strip()
        summary = str(page.get("summary") or "").strip()
        content = str(page.get("content") or page.get("markdown") or page.get("text") or "").strip()
        lines.append(f"#### {title}")
        if url:
            lines.append(f"URL: {url}")
        if summary:
            lines.append(f"**Summary:** {summary}")
        if content:
            lines.append(content)
        lines.append("")
    return "\n".join(lines).strip()


def format_transcript_markdown(payload: dict[str, Any]) -> str:
    inner = payload.get("result") if isinstance(payload.get("result"), dict) else payload
    text = ""
    if isinstance(inner, dict):
        text = str(inner.get("text") or inner.get("transcript") or "").strip()
        if not text and isinstance(inner.get("result"), dict):
            text = str(inner["result"].get("text") or "").strip()
    if text:
        cost_str = _format_cost(payload)
        prefix = f"### Helve Transcript ({cost_str})\n\n" if cost_str else "### Helve Transcript\n\n"
        return prefix + text
    job_id = payload.get("job_id") or (inner.get("id") if isinstance(inner, dict) else None)
    status = payload.get("status") or (inner.get("status") if isinstance(inner, dict) else "queued")
    if job_id:
        return f"Transcription job `{job_id}` is currently `{status}`."
    return json.dumps(payload, indent=2, ensure_ascii=False)
