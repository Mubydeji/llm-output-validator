"""Model clients. The model name and key come from the environment, never from the code."""
import os
import time

from .prompt import build_prompt

DEFAULT_MODEL = "gemini-3.6-flash"
RETRY_CODES = {429, 500, 502, 503, 504}


def model_name():
    """Set LLM_MODEL to change the model without editing code."""
    return os.environ.get("LLM_MODEL") or DEFAULT_MODEL


class GeminiClient:
    """Sends one note to a Gemini model and returns the raw text answer."""

    def __init__(self, api_key=None, model=None, max_tries=5, timeout_seconds=45):
        api_key = api_key or os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("No Gemini key found. Set the GEMINI_API_KEY environment variable.")
        from google import genai  # imported here so tests and CI never need a key or network

        from google.genai import types

        # A call that never answers must fail, not hang. The timeout is in milliseconds.
        self._client = genai.Client(
            api_key=api_key, http_options=types.HttpOptions(timeout=int(timeout_seconds * 1000))
        )
        self.model = model or model_name()
        self.max_tries = max_tries

    def extract(self, note_text):
        from google.genai import errors, types

        # Extraction needs no long reasoning. A low thinking level keeps each call fast.
        # LLM_THINKING can set MINIMAL, LOW, MEDIUM or HIGH, or "off" to leave the model default.
        level = (os.environ.get("LLM_THINKING") or "LOW").upper()
        settings = {"temperature": 0.0, "response_mime_type": "application/json"}
        use_thinking = level != "OFF"
        for attempt in range(1, self.max_tries + 1):
            config = types.GenerateContentConfig(
                **settings,
                **({"thinking_config": types.ThinkingConfig(thinking_level=level)} if use_thinking else {}),
            )
            try:
                response = self._client.models.generate_content(
                    model=self.model, contents=build_prompt(note_text), config=config
                )
                pause = float(os.environ.get("LLM_DELAY") or 0)  # spacing between calls, to stay under rate limits
                if pause:
                    time.sleep(pause)
                return (response.text or "").strip()
            except errors.APIError as e:
                if use_thinking and e.code == 400 and "thinking" in str(e).lower():
                    use_thinking = False  # this model does not accept the setting: retry without it
                    continue
                if e.code not in RETRY_CODES or attempt == self.max_tries:
                    raise
                time.sleep(20 * attempt if e.code == 429 else 2**attempt)


class FakeClient:
    """Returns canned answers, so tests run offline. `answers` maps a note text to raw output."""

    def __init__(self, answers, model="fake"):
        self.answers = answers
        self.model = model
        self.calls = []

    def extract(self, note_text):
        self.calls.append(note_text)
        return self.answers[note_text]
