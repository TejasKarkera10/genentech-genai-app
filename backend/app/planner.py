"""Planning + grounded answer composition.

The planner decides which tools to call for a message; the composer turns
retrieved trials into a grounded, cited answer. Both have a deterministic,
key-free implementation and an optional live-LLM path (Claude via
langchain-anthropic when ANTHROPIC_API_KEY is set), behind one interface so
the rest of the app never changes.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from app.tools import GATED_TOOLS

_NCT_RE = re.compile(r"NCT\d{8}", re.IGNORECASE)
_AREAS = [
    "breast cancer", "lung cancer", "lymphoma", "multiple sclerosis",
    "rheumatoid arthritis", "alzheimer", "macular degeneration", "hemophilia",
]


@dataclass
class Step:
    tool: str
    args: dict
    gated: bool = False


@dataclass
class Plan:
    intent: str  # "trial_detail" | "patient_summary" | "search"
    steps: list[Step] = field(default_factory=list)
    rationale: str = ""


def plan(message: str) -> Plan:
    """Rule-based plan. Deterministic and unit-testable."""
    msg = message.lower()
    nct = _NCT_RE.search(message)

    wants_patient = any(
        p in msg for p in ["patient summary", "plain language", "plain-language",
                            "explain to a patient", "patient-facing", "for a patient"]
    )

    if wants_patient:
        # Patient summary is a gated action. First make sure we have a trial:
        # use the cited NCT id, else search and target the top hit.
        steps: list[Step] = []
        if nct:
            steps.append(Step("get_trial", {"nct_id": nct.group().upper()}))
        else:
            steps.append(Step("search_trials", {"query": message}))
        steps.append(
            Step("draft_patient_summary", {"nct_id": nct.group().upper() if nct else None},
                 gated=True)
        )
        return Plan("patient_summary", steps,
                    "Patient-facing summary requested; gating the draft for approval.")

    if nct:
        return Plan("trial_detail",
                    [Step("get_trial", {"nct_id": nct.group().upper()})],
                    "A specific NCT id was referenced.")

    status = "RECRUITING" if "recruit" in msg else None
    args = {"query": message}
    if status:
        args["status"] = status
    return Plan("search", [Step("search_trials", args)],
                "General query; searching the trials corpus.")


def is_gated(tool_name: str) -> bool:
    return tool_name in GATED_TOOLS


# ---------------------------------------------------------------- composer
def compose_answer(intent: str, message: str, results: list) -> str:
    """Deterministic grounded answer from tool results (key-free path)."""
    llm = _maybe_llm()
    if llm is not None:
        try:
            return llm(intent, message, results)
        except Exception:
            pass

    if intent == "search":
        trials = results[0] if results else []
        if not trials:
            return ("I could not find trials matching that query. Try a condition "
                    "such as breast cancer, multiple sclerosis, or Alzheimer disease.")
        top = trials[0]
        lines = [
            f"I found {len(trials)} trials related to your query. The closest match "
            f"is {top['nct_id']}, \"{top['title']}\" - a {top['phase']} "
            f"{top['status'].lower().replace('_', ' ')} study"
            + (f" sponsored by {top['sponsor']}." if top.get("sponsor") else "."),
        ]
        if len(trials) > 1:
            others = ", ".join(t["nct_id"] for t in trials[1:4])
            lines.append(f"Other relevant trials include {others}.")
        lines.append("Select any trial below to see details, or ask for a "
                     "plain-language patient summary.")
        return " ".join(lines)

    if intent == "trial_detail":
        t = results[0] if results else {}
        if not t or t.get("error"):
            return "I could not find that trial. Please check the NCT id."
        return (f"{t['nct_id']} is \"{t['title']}\", a {t['phase']} "
                f"{t['status'].lower().replace('_', ' ')} trial in {t['area']}. "
                f"{t.get('summary', '')[:600]}")

    if intent == "patient_summary":
        t = results[-1] if results else {}
        if not t or t.get("error"):
            return "I could not draft a summary; the trial was not found."
        return _plain_language(t)

    return "Here is what I found."


def _plain_language(t: dict) -> str:
    summary = t.get("summary", "")
    elig = t.get("eligibility", "")
    parts = [
        f"In plain language: this study ({t['nct_id']}) is looking at a new "
        "approach for people with this condition.",
    ]
    if summary:
        parts.append("What it involves: " + _shorten(summary, 400))
    if elig:
        parts.append("Who may take part: " + _shorten(elig, 300))
    parts.append("This is general information, not medical advice - a doctor "
                 "should confirm whether any trial is right for a given patient.")
    return " ".join(parts)


def _shorten(text: str, n: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + "..."


def _maybe_llm():
    """Return a live-LLM composer if a key + package are available, else None."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    try:
        from langchain_anthropic import ChatAnthropic
    except Exception:
        return None

    model = ChatAnthropic(model="claude-sonnet-5", max_tokens=500)

    def _compose(intent: str, message: str, results: list) -> str:
        context = str(results)[:4000]
        prompt = (
            "You are a clinical-trials assistant for a pharma team. Using ONLY "
            "the tool results below, answer the user's message in under 130 "
            "words, citing NCT ids. If drafting a patient summary, use plain "
            "language and add that it is not medical advice.\n\n"
            f"User: {message}\nTool results: {context}"
        )
        return model.invoke(prompt).content

    return _compose
