import json
import re


def parse_json(raw):
    """Return (parsed dict, None) or (None, error message)."""
    try:
        return json.loads(raw), None
    except (json.JSONDecodeError, TypeError):
        pass
    match = re.search(r"\{.*\}", raw or "", re.DOTALL)
    if not match:
        return None, "No JSON found in output"
    try:
        return json.loads(match.group()), None
    except json.JSONDecodeError as e:
        return None, f"JSON parse error: {e}"
