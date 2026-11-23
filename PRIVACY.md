# Privacy Policy — Helve Dify Plugin

This plugin connects your Dify workspace to the Helve API (`https://helve.dev`) so your workflows and agents can run web search, page extraction, audio transcription, and other cataloged API tools with a single prepaid API key.

## What data is sent

When a tool in this plugin runs, it sends only the parameters you or your workflow provide (for example: search queries, target webpage URLs, audio URLs, or tool-specific JSON arguments) along with your Helve API key in the `Authorization` HTTP header and a `X-Helve-Client: dify-plugin` client identifier header over HTTPS to `https://helve.dev`.

During credential validation on plugin installation, the plugin performs a zero-credit authenticated check against `https://helve.dev/v1/jobs/...` to verify that your API key is valid. No user prompts or workspace data are sent during validation.

## What data is stored

- **By this plugin:** None. The plugin is stateless and does not store, cache, or log your API key, prompts, queries, or tool responses on disk.
- **By Helve (`helve.dev`):** Helve processes requests to route them to the selected upstream provider (such as Exa, Firecrawl, Tavily, Brave, Serper, ElevenLabs, Deepgram, or AssemblyAI) and records metered billing metadata (tool ID, status, and USD cost). Helve does not sell user data or train models on your requests.

## Third-party services

Requests made through Helve are routed to the upstream API provider selected for that tool call. See Helve's full privacy policy at [https://helve.dev/privacy](https://helve.dev/privacy) or contact `daniel.foster@helve.dev` with any questions.
