# Resume Matcher AI

Deterministic, CPU-only synthetic data pipeline and upcoming hybrid resume-matching service.

## Quickstart (3 Steps)

1. Create and activate a virtual environment, then install pinned dependencies:
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
2. Generate the deterministic synthetic dataset (seed=42):
   $env:PYTHONPATH="src"
   python -m matcher.data_gen --seed 42 --output-dir data/synthetic
3. Run the test suite:
   $env:PYTHONPATH="src"
   pytest -q
