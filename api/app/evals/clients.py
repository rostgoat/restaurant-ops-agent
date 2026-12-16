from __future__ import annotations

import os

import anthropic

OPENROUTER = "https://openrouter.ai/api"

# One host per model: OpenRouter otherwise picks one per request, and hosts
# serve the same model at different precision and price.
HOSTS = {"moonshotai/kimi-k3.1-pro": "moonshotai/mxfp4"}


def agent_client(model: str) -> anthropic.Anthropic:
    if model not in HOSTS:
        return anthropic.Anthropic()

    return anthropic.Anthropic(base_url=OPENROUTER, auth_token=os.environ["OPENROUTER_API_KEY"])
