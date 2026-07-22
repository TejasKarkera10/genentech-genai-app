.PHONY: setup backend frontend test data record

# One-time setup for both tiers.
setup:
	cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
	cd frontend && npm install

# Run the FastAPI + LangChain backend (streaming agent) on :8000.
backend:
	cd backend && .venv/bin/python -m uvicorn app.main:app --reload --port 8000

# Run the React dev server. Point it at the backend for the live agent:
#   VITE_API_BASE=http://localhost:8000 make frontend
frontend:
	cd frontend && VITE_BASE=/ npm run dev

# Backend + frontend test suites.
test:
	cd backend && .venv/bin/python -m pytest -q
	cd frontend && npm run test

# Refresh the clinical-trials corpus from ClinicalTrials.gov.
data:
	cd backend && PYTHONPATH=. .venv/bin/python -m app.fetch_data

# Re-record demo transcripts for the offline/static build.
record:
	cd backend && PYTHONPATH=. .venv/bin/python -m app.record_demo
