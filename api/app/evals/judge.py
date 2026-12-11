"""
A second model grades a prose rule answer against a reference answer the
author wrote. It runs only after the code checks pass, so it never excuses a
missing citation; it decides whether the answer reaches the reference's
conclusion. Its model is never the agent's model.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import anthropic

from app.agent.pricing import cost_usd
from app.agent.trace import Trace, Usage
from app.policies.chunks import read_corpus, read_policies

MODEL = "claude-opus-5-5"

SYSTEM = """\
You grade one answer from an assistant that reads a restaurant's sales data and the \
documents it operates under. You are given the owner's question, the assistant's answer, \
the text of the sections the answer cited, and a reference answer written by the test's \
author. Decide whether the assistant's answer reaches the same conclusion as the reference \
and makes no claim that the reference or the cited sections contradict. Extra correct \
detail is fine. Length, tone and format do not matter. Reply with one word, PASS or FAIL, \
then one sentence saying why."""


@dataclass
class Verdict:
    outcome: str  # pass | fail | error
    reason: str
    model: str
    usage: dict[str, int]
    cost_usd: float


def section_bodies(policies: Path, corpus: Path) -> dict[tuple[int | None, str], str]:
    """Every section's text by (merchant, label), so the judge reads what the agent cited."""
    chunks = read_policies(policies) + (read_corpus(corpus) if corpus.exists() else [])

    return {(c.merchant_id, c.label): c.body for c in chunks}


class Judge:
    def __init__(
        self,
        client: anthropic.Anthropic,
        sections: dict[tuple[int | None, str], str],
        model: str = MODEL,
    ) -> None:
        self.client = client
        self.sections = sections
        self.model = model

    def __call__(self, case: dict[str, Any], trace: Trace, cited: list[str]) -> Verdict:
        prompt = self.prompt(case, trace, cited)

        try:
            reply = self.client.messages.create(
                model=self.model,
                max_tokens=1500,
                output_config={"effort": "low"},
                system=[{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": prompt}],
            )
        except anthropic.APIError as e:
            return Verdict("error", f"the judge's request failed: {e}", self.model, {}, 0.0)
        text = "".join(b.text for b in reply.content if b.type == "text").strip()
        usage = Usage(
            input_tokens=reply.usage.input_tokens,
            cache_read_tokens=reply.usage.cache_read_input_tokens or 0,
            cache_write_tokens=reply.usage.cache_creation_input_tokens or 0,
            output_tokens=reply.usage.output_tokens,
        )

        return parse(text, self.model, usage)

    def prompt(self, case: dict[str, Any], trace: Trace, cited: list[str]) -> str:
        sections = (
            "\n\n".join(f"[{label}]\n{self.body(case['merchant_id'], label)}" for label in cited)
            or "(the answer cited nothing)"
        )

        return (
            f"OWNER'S QUESTION\n{case['question']}\n\n"
            f"ASSISTANT'S ANSWER\n{trace.answer or ''}\n\n"
            f"SECTIONS THE ANSWER CITED\n{sections}\n\n"
            f"REFERENCE ANSWER\n{case['reference']}"
        )

    def body(self, merchant_id: int, label: str) -> str:
        own = self.sections.get((merchant_id, label))

        return own if own is not None else self.sections.get((None, label), "(section not found)")


VERDICT = re.compile(r"^\W*(PASS|FAIL)\b\W*", re.IGNORECASE)


def parse(text: str, model: str, usage: Usage) -> Verdict:
    """'PASS: the answer says...' -> a pass verdict with the sentence as its reason."""
    m = VERDICT.match(text)
    word = m.group(1).upper() if m else ""
    reason = text[m.end() :].strip() if m else text

    if word not in ("PASS", "FAIL"):
        reason = f"the judge's reply did not start with PASS or FAIL: {text[:120]}"

        return Verdict("error", reason, model, asdict(usage), cost_usd(model, usage))

    return Verdict(word.lower(), reason, model, asdict(usage), cost_usd(model, usage))
