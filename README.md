# Helve — Dify Plugin

**Skip separate Firecrawl, ElevenLabs, Deepgram & Exa monthly plans.** Drop multi-engine web search, anti-block page extraction (**$0 on failed calls or Cloudflare challenge pages**), durable audio transcription, and **330+ APIs across 260+ providers** into any Dify Chatflow, Workflow, or Agent behind **one prepaid API key**.

- **0% per-call markup** — pay upstream provider cost only, with no monthly seat fees
- **Hard `spend_limit_usd` caps** — set a per-call USD ceiling on every tool node (Helve returns HTTP `402 spend_limit_exceeded` before overspending)
- **$0 zero-cost failed calls** — blocked scrapes, Cloudflare challenges, and upstream errors are never billed
- **$1.00 free starter credit** (~1,000 Serper searches or ~1,000 Exa scrapes) + **1:1 first top-up match up to +$10** (`add $5 -> get $10`, `add $10 -> get $20`)

Source repository: [https://github.com/helve-dev/dify-plugin-helve](https://github.com/helve-dev/dify-plugin-helve)

## Setup

1. Install **Helve** from the Dify Marketplace (or upload the `.difypkg` in Dify Studio -> **Plugins**).
2. Create a free account and copy a live API key (`sk_live_...`) from [https://helve.dev/dashboard](https://helve.dev/dashboard) ($1.00 free credit included, no credit card required).
3. Paste your `sk_live_...` key into the **Helve** plugin settings in Dify. Credential validation uses a zero-credit authenticated check against `https://helve.dev` — installing the plugin costs `$0.00`.

### Connection Requirements

- Outbound HTTPS access to `https://helve.dev` (port 443).
- No local binaries, no filesystem access, and no third-party provider keys required.

## Included Tools

| Tool | Underlying Helve API | What it does |
| --- | --- | --- |
| **Web Search (`search_web`)** | `helve.web_search` | Multi-engine search across Exa, Tavily, Brave, Serper, Perplexity, Firecrawl, Parallel, Linkup, Valyu, Jina, or `fusion` consensus mode. |
| **Extract Web Page (`extract_page`)** | `helve.web_extract` | Anti-block Markdown/text extraction for 1–20 URLs with optional focus query and `$0` zero-cost failed calls on Cloudflare blocks. |
| **Transcribe Audio / Video (`transcribe_audio`)** | `helve.audio_transcribe` + `GET /v1/jobs/{id}` | Durable speech-to-text via ElevenLabs Scribe, Deepgram Nova-3, or AssemblyAI with optional speaker diarization and built-in job polling. |
| **Call Any Helve Tool (`call_any_tool`)** | `POST /v1/tools/call` | Invoke any of Helve's 330+ cataloged tools (`sec_edgar.search_filings`, `exa.find_similar`, `brave.news_search`, `openrouter.chat`, `github.search_repositories`, etc.). Browse the catalog at [https://helve.dev/tools](https://helve.dev/tools). |

Every tool supports an optional `spend_limit_usd` cap and sends `X-Helve-Client: dify-plugin` for request attribution.

## Importable Dify DSL Templates

Ready-to-import YAML workflows are included in the source repository under `templates/`:

1. **[`templates/01-research-brief-chatflow.yml`](https://github.com/helve-dev/dify-plugin-helve/blob/main/templates/01-research-brief-chatflow.yml)** — Multi-engine consensus web search (`fusion`, `$0.05` spend cap) -> cited Markdown research brief Chatflow.
2. **[`templates/02-audio-to-action-items-workflow.yml`](https://github.com/helve-dev/dify-plugin-helve/blob/main/templates/02-audio-to-action-items-workflow.yml)** — Diarized audio/video transcription (`$0.25` spend cap) -> structured decisions, action items, and open questions Workflow.

Import either file in Dify Studio via **Studio -> Import DSL file**.

## Privacy & Support

- Privacy policy: [`PRIVACY.md`](./PRIVACY.md) and [https://helve.dev/privacy](https://helve.dev/privacy)
- Documentation: [https://docs.helve.dev](https://docs.helve.dev)
- Contact: `daniel.foster@helve.dev`
