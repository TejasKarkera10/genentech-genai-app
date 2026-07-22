"""Agent tools, defined with LangChain's tool interface.

These are the capabilities the agent can call. `search_trials` and
`get_trial` are read-only and run automatically. `draft_patient_summary`
is a *gated* action: because a patient-facing summary is a higher-stakes
output in a regulated setting, the agent must request human approval before
it runs - the human-in-the-loop pattern the UI visualizes.
"""

from __future__ import annotations

from langchain_core.tools import tool

from app.rag import get_retriever

# Tools that require explicit human approval before execution.
GATED_TOOLS = {"draft_patient_summary"}


def _trial_brief(t: dict) -> dict:
    return {
        "nct_id": t["nct_id"],
        "title": t["title"],
        "area": t["area"],
        "phase": t["phase"],
        "status": t["status"],
        "conditions": t.get("conditions", [])[:4],
        "interventions": t.get("interventions", [])[:4],
        "sponsor": t.get("sponsor", ""),
        "enrollment": t.get("enrollment"),
        "score": t.get("_score"),
    }


@tool
def search_trials(query: str, status: str | None = None) -> list[dict]:
    """Search clinical trials by condition, intervention, or free text.

    Optionally filter by recruitment status (e.g. 'RECRUITING'). Returns up
    to five ranked trials as structured records.
    """
    hits = get_retriever().search(query, k=5, status=status)
    return [_trial_brief(t) for t in hits]


@tool
def get_trial(nct_id: str) -> dict:
    """Look up a single clinical trial's full details by its NCT id."""
    t = get_retriever().get(nct_id)
    if not t:
        return {"error": f"No trial found with id {nct_id}"}
    return {
        **_trial_brief(t),
        "summary": t.get("summary", ""),
        "eligibility": t.get("eligibility", ""),
        "min_age": t.get("min_age", ""),
        "sex": t.get("sex", ""),
    }


@tool
def draft_patient_summary(nct_id: str) -> dict:
    """Draft a plain-language, patient-facing summary of a trial.

    GATED: requires human approval before running, because patient-facing
    clinical content is a higher-stakes output under regulatory review.
    """
    t = get_retriever().get(nct_id)
    if not t:
        return {"error": f"No trial found with id {nct_id}"}
    return {
        "nct_id": nct_id,
        "title": t["title"],
        "summary": t.get("summary", ""),
        "eligibility": t.get("eligibility", ""),
    }


TOOLS = [search_trials, get_trial, draft_patient_summary]
TOOLS_BY_NAME = {t.name: t for t in TOOLS}
