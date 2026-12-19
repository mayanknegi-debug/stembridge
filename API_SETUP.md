# STEMBridge AI API Setup Guide

STEMBridge uses **strictly two** AI API configurations, both targeting **Qwen-VL-OCR** with OpenAI-compatible `/chat/completions` vision request/response formats.

No third AI provider (no Gemini, OpenAI, DeepSeek, etc.) is used or permitted.

## Environment Variables

Configure these in `.env` (never commit `.env` to git; never expose keys in frontend code):

```env
QWEN_API_1_KEY=your-primary-key
QWEN_API_1_BASE_URL=https://dashscope-intl.aliyuncs.com/compatible-mode/v1
QWEN_API_1_MODEL=qwen-vl-ocr

QWEN_API_2_KEY=your-secondary-key-from-independent-account
QWEN_API_2_BASE_URL=https://dashscope-intl.aliyuncs.com/compatible-mode/v1
QWEN_API_2_MODEL=qwen-vl-ocr

AI_PRIMARY_API=1
AI_FAILOVER_ENABLED=true
FREE_QUOTA_ONLY=true
```

## Important Quota Notice

> **Two API keys from the same provider account may share quota.**
> Do not assume that creating two keys under one account doubles free usage.
> `API 2` must be an **independent provider account** or an **independently provisioned compatible service** (e.g., an independent DashScope account or a self-hosted vLLM Qwen-VL-OCR endpoint).

## Failover & Free-Quota Rules

1. STEMBridge always calls `AI_PRIMARY_API` (default `1`) first.
2. If API 1 returns an outage (`5xx`), timeout, rate limit (`429`), or quota exhaustion (`402`/`403`/quota error), STEMBridge records the error, respects any `Retry-After` header, and fails over to API 2 (when `AI_FAILOVER_ENABLED=true`).
3. If both API 1 and API 2 are unavailable, the job pauses (`paused_quota` or `paused_unavailable`) with all extracted pages preserved in SQLite/PostgreSQL so it can be resumed later via **Resume Job**.
4. When `FREE_QUOTA_ONLY=true`, any provider marked `QWEN_API_*_IS_PAID=true` or exceeding `QWEN_API_*_FREE_TOKEN_LIMIT` is blocked before any request is sent.
5. Keys are never rotated to bypass provider rate limits.
