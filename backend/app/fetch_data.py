"""Fetch a curated clinical-trials corpus from ClinicalTrials.gov (v2 API).

Genentech's therapeutic focus is oncology, immunology, neuroscience, and
ophthalmology, so we pull recent interventional trials across those areas.
The result is cached to data/trials.json so the app runs fully offline and
reproducibly. Public API, no key required.

Run:  python -m app.fetch_data
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import requests

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
OUT = DATA_DIR / "trials.json"
API = "https://clinicaltrials.gov/api/v2/studies"

CONDITIONS = [
    "breast cancer",
    "lung cancer",
    "lymphoma",
    "multiple sclerosis",
    "rheumatoid arthritis",
    "Alzheimer disease",
    "macular degeneration",
    "hemophilia",
]


def _get(cond: str, page_size: int = 40) -> list[dict]:
    params = {
        "query.cond": cond,
        "filter.overallStatus": "RECRUITING|ACTIVE_NOT_RECRUITING|COMPLETED",
        "pageSize": page_size,
        "format": "json",
        "sort": "LastUpdatePostDate:desc",
    }
    r = requests.get(API, params=params, timeout=30)
    r.raise_for_status()
    return r.json().get("studies", [])


def _flatten(study: dict, area: str) -> dict | None:
    p = study.get("protocolSection", {})
    ident = p.get("identificationModule", {})
    status = p.get("statusModule", {})
    design = p.get("designModule", {})
    desc = p.get("descriptionModule", {})
    arms = p.get("armsInterventionsModule", {})
    elig = p.get("eligibilityModule", {})
    conds = p.get("conditionsModule", {})
    sponsor = p.get("sponsorCollaboratorsModule", {})

    nct = ident.get("nctId")
    if not nct:
        return None
    interventions = [
        i.get("name") for i in arms.get("interventions", []) if i.get("name")
    ]
    return {
        "nct_id": nct,
        "title": ident.get("briefTitle", ""),
        "area": area,
        "status": status.get("overallStatus", ""),
        "phase": ", ".join(design.get("phases", []) or ["N/A"]),
        "conditions": conds.get("conditions", []),
        "interventions": interventions,
        "sponsor": sponsor.get("leadSponsor", {}).get("name", ""),
        "enrollment": design.get("enrollmentInfo", {}).get("count"),
        "summary": desc.get("briefSummary", "").strip(),
        "eligibility": elig.get("eligibilityCriteria", "").strip(),
        "min_age": elig.get("minimumAge", ""),
        "sex": elig.get("sex", ""),
    }


def fetch(force: bool = False) -> list[dict]:
    DATA_DIR.mkdir(exist_ok=True)
    if OUT.exists() and not force:
        return json.loads(OUT.read_text())

    seen, out = set(), []
    for cond in CONDITIONS:
        for study in _get(cond):
            flat = _flatten(study, area=cond)
            if flat and flat["nct_id"] not in seen and flat["summary"]:
                seen.add(flat["nct_id"])
                out.append(flat)
        time.sleep(0.3)

    OUT.write_text(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    trials = fetch(force=True)
    print(f"fetched {len(trials)} trials across {len(CONDITIONS)} areas")
    print("sample:", trials[0]["nct_id"], "-", trials[0]["title"][:70])
