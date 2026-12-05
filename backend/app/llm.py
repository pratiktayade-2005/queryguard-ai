import os
from pydantic import ValidationError
from dotenv import load_dotenv, find_dotenv
from google import genai
from google.genai import types, errors

load_dotenv(find_dotenv())

MODEL = os.getenv("LLM_MODEL", "gemini-3.5-flash")


class LLMError(Exception):
    pass


def _generate(prompt: str, config: types.GenerateContentConfig):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise LLMError("GEMINI_API_KEY is missing in the .env file.")

    client = genai.Client(api_key=api_key)

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=config,
        )
    except errors.APIError as e:
        if e.code == 429:
            raise LLMError("The AI service is busy or the free limit is reached. Wait a minute and try again.")
        if e.code in (401, 403) or "API key" in str(e):
            raise LLMError("The API key was not accepted. Check GEMINI_API_KEY in .env.")
        if e.code == 404:
            raise LLMError(f"The model '{MODEL}' was not found. Check LLM_MODEL in .env.")
        raise LLMError(f"The AI service returned an error (code {e.code}).")

    if not response.text:
        raise LLMError("The AI service returned an empty answer.")
    return response


def ask_llm(prompt: str, system: str = "") -> str:
    config = types.GenerateContentConfig(system_instruction=system or None)
    return _generate(prompt, config).text.strip()


def ask_llm_structured(prompt: str, response_model, system: str = ""):
    config = types.GenerateContentConfig(
        system_instruction=system or None,
        response_mime_type="application/json",
        response_schema=response_model,
    )
    response = _generate(prompt, config)

    if isinstance(response.parsed, response_model):
        return response.parsed

    try:
        return response_model.model_validate_json(response.text)
    except (ValidationError, ValueError):
        raise LLMError("The AI answer did not match the expected format.")

    