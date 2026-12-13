"""
config.py - the ONLY file you need to edit.

Paste your Anthropic API key below (get one at console.anthropic.com).
  API_KEY = "sk-ant-..."
Leave it empty to run in DEMO MODE (rule-based, no API calls, free).

⚠️  Delete your key from this file before you push the project to GitHub
    or share the zip. A leaked key can be used by anyone and billed to you.
"""
import os

API_KEY = ""          # <-- paste your key here

# Models (see docs.claude.com for the current list)
MODEL = "claude-sonnet-5-5"      # judging candidates: needs careful reasoning
FAST_MODEL = "claude-haiku-5-5"  # extraction: cheaper and faster

TEMPERATURE = 0.0                # deterministic, repeatable scoring
MAX_RETRIES = 4
CACHE_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs", "llm_cache")  # same input = no second API charge

# Final score = 50% LLM rubric score + 50% evidence-coverage score (computed in code)
W_LLM, W_COVERAGE = 0.5, 0.5
SHORTLIST_AT, MAYBE_AT = 70, 45  # final-score thresholds

# Falls back to the ANTHROPIC_API_KEY environment variable if set (optional)
API_KEY = API_KEY or os.environ.get("ANTHROPIC_API_KEY", "")
DEMO_MODE = not API_KEY
