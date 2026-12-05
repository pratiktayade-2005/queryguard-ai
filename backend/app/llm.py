import os
from dotenv import load_dotenv, find_dotenv
from google import genai
from google.genai import types, errors

load_dotenv(find_dotenv())

MODEL = os.getenv("LLM_MODEL", "gemini-3.5-flash")


class LLMError(Exception):
    pass


def ask_llm(prompt: str, system: str = "") -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise LLMError("GEMINI_API_KEY is missing in the .env file.")

    client = genai.Client(api_key=api_key)
    config = types.GenerateContentConfig(system_instruction=system or None)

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
    return response.text.strip()