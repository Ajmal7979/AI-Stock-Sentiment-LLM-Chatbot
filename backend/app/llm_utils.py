# backend/app/llm_utils.py
import json
import re
from typing import Tuple, Optional, Any

def find_first_json(text: str) -> Optional[str]:
    """
    Find and return the first JSON object substring in `text`.
    It scans for the first '{' then finds the matching '}' using a stack.
    Returns None if no balanced JSON object is found.
    """
    if not text:
        return None
    start = None
    stack = 0
    for i, ch in enumerate(text):
        if ch == '{':
            if start is None:
                start = i
            stack += 1
        elif ch == '}':
            if stack > 0:
                stack -= 1
                if stack == 0 and start is not None:
                    # return substring from start..i inclusive
                    return text[start:i+1]
    return None

def safe_parse_json(text: str) -> Tuple[Optional[Any], Optional[str]]:
    """
    Attempts to parse `text` as JSON.
    Returns (parsed_object, None) on success.
    If it fails, tries to extract first {...} and parse that.
    Returns (None, error_message) if parsing wasn't possible.
    """
    if text is None:
        return None, "no text"
    # try direct load first
    try:
        parsed = json.loads(text)
        return parsed, None
    except Exception as e:
        # try to find a JSON substring
        candidate = find_first_json(text)
        if candidate:
            try:
                parsed = json.loads(candidate)
                return parsed, None
            except Exception as e2:
                return None, f"failed to parse extracted json: {e2}; original error: {e}"
        else:
            # maybe the model returned JSON-lines or multiple JSON objects separated by newlines
            # try to find the first line that looks like JSON
            lines = [l.strip() for l in text.splitlines() if l.strip()]
            for ln in lines:
                if ln.startswith('{') and ln.endswith('}'):
                    try:
                        parsed = json.loads(ln)
                        return parsed, None
                    except Exception:
                        continue
            return None, f"no JSON found; original error: {e}"
