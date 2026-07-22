"""Record agent event transcripts for the front-end's offline demo mode.

The React app can replay these bundled transcripts with zero backend, which
is what lets the front-end deploy as a static site (GitHub Pages) and still
demonstrate the full streaming / tool-call / approval experience. Run after
any agent change:  python -m app.record_demo
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from app.agent import stream_agent

OUT = Path(__file__).resolve().parents[2] / "frontend" / "src" / "demo" / "transcripts.json"

# (id, prompt, optional approval continuation)
SCENARIOS = [
    {"id": "search", "label": "Find breast cancer immunotherapy trials",
     "message": "Find breast cancer immunotherapy trials"},
    {"id": "recruiting", "label": "Recruiting multiple sclerosis trials",
     "message": "recruiting multiple sclerosis trials"},
    {"id": "detail", "label": "Details on a specific trial",
     "message": "Tell me about NCT02954874"},
    {"id": "gated", "label": "Patient summary (needs approval)",
     "message": "Give me a plain language patient summary for NCT02954874",
     "approve": {"tool": "draft_patient_summary", "args": {"nct_id": "NCT02954874"}}},
]


async def _run(message, approve=None):
    return [e async for e in stream_agent(message, approve=approve)]


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out = []
    for sc in SCENARIOS:
        entry = {"id": sc["id"], "label": sc["label"], "message": sc["message"],
                 "events": asyncio.run(_run(sc["message"]))}
        if sc.get("approve"):
            entry["approval"] = sc["approve"]
            entry["approvedEvents"] = asyncio.run(
                _run("approved", approve=sc["approve"]))
        out.append(entry)
    OUT.write_text(json.dumps(out, indent=2))
    print(f"wrote {len(out)} transcripts to {OUT}")


if __name__ == "__main__":
    main()
