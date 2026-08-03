import yaml
import google.genai as genai
from typing import Any
from .logger import Logger

# --- Prompts ---

GEMINI_GENERATE_DESCRIPTION_PROMPT = """
Today's Date: {date}

Write me captions for {topic} on Tiktok/Instagram Reels/Youtube Shorts. Focus on SEO optimization, Keyword usage, and Grammar/spelling. I am providing both my transcript for the video as well as a previous example captions from Tiktok to give you an idea of formatting:

TRANSCRIPT:
{transcript}

EXAMPLE CAPTION 1: {title1}
{caption1}

EXAMPLE CAPTION 2: {title2}
{caption2}

EXAMPLE CAPTION 3: {title3}
{caption3}
"""

GEMINI_PROOFREAD_DESCRIPTION_PROMPT = """
How is this caption? This is my rough draft after getting inspiration from GEMINI. Focus in Keyword usage, SEO Optimization, Spelling and Grammar, and not using and words that would hurt the algorithm.

{caption}
"""

# --- Client Initialization ---


def create_gemini_client(api_keys_path="api_keys.yml"):
    """Reads API key from YAML and initializes the Google GenAI client."""
    try:
        with open(api_keys_path, "r", encoding="utf-8") as f:
            yml = yaml.safe_load(f)
    except Exception as e:
        Logger.error(f"Could not read {api_keys_path}: {e}")
        return None

    api_key = yml.get("gemini", {}).get("api_key")
    if not api_key:
        Logger.error("Gemini API Key not found.")
        return None

    return genai.Client(api_key=api_key)


# --- Chat Management ---


def create_gemini_chat(client: Any, model: str = "gemini-2.5-flash"):
    """Starts a stateful chat session to maintain context between multiple calls."""
    return client.chats.create(model=model)


def call_gemini(prompt: str, chat: Any):
    """Sends a message through the chat object (maintains history)."""
    return chat.send_message(prompt)
