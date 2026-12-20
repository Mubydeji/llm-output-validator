.PHONY: setup test security rerun all
PY ?= python3
VENV := .venv

setup:
	$(PY) -m venv $(VENV)
	$(VENV)/bin/pip install -q -r requirements-dev.txt google-genai==3.12.0

test: setup
	$(VENV)/bin/python -m pytest -q

# Needs GEMINI_API_KEY in the environment. Optional: LLM_MODEL to pick another model.
rerun: setup
	$(VENV)/bin/python -m llm_validator rerun

security:
	scripts/check_authors.sh
	gitleaks detect --source . --log-opts="--all" --redact --config .gitleaks.toml

all: test security
