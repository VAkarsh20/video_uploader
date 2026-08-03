import pyperclip
from pathlib import Path
import os

try:
    from .logger import Logger
    from .description_extractor import extract_topic_and_description
except (ImportError, ValueError):
    from logger import Logger
    from description_extractor import extract_topic_and_description

class YoutubeTagsGenerator:
    """
    Handles generation of YouTube tags using timeskip.io via a manual clipboard hybrid workflow.
    """

    def generate_tags(self, topic: str, description: str) -> list[str]:
        """
        Copies description to clipboard, prints the generation URL,
        and prompts the user to input/paste the generated tags.
        """
        # Copy description to clipboard for the user
        try:
            pyperclip.copy(description)
            clipboard_status = "Successfully copied description to your clipboard! 📋"
        except Exception as e:
            clipboard_status = f"Failed to auto-copy to clipboard: {e}"

        print("\n" + "=" * 70)
        print(" YOUTUBE TAG GENERATION (MANUAL HYBRID WORKFLOW) ".center(70, "="))
        print("=" * 70)
        print(f"[*] {clipboard_status}")
        print("[*] Open the tag generator website in your browser:")
        print("    👉 https://timeskip.io/tools/youtube-tags-generator")
        print("\n[INSTRUCTIONS]:")
        print(" 1. Paste the description (Ctrl+V / Cmd+V) on the website.")
        print(" 2. Solve the Cloudflare/Turnstile captcha and click 'Generate Tags'.")
        print(" 3. Click the 'Copy' button on the website to copy the tags.")
        print(" 4. Return here and press Enter (or paste them below).")
        print("=" * 70)

        user_input = input("\nPaste tags here OR press Enter to read from clipboard: ").strip()

        tags_string = ""
        if user_input:
            tags_string = user_input
        else:
            try:
                tags_string = pyperclip.paste().strip()
                if tags_string:
                    print("[*] Successfully read tags from your clipboard!")
                else:
                    print("[!] Clipboard was empty. No tags read.")
            except Exception as e:
                print(f"[!] Failed to read from clipboard: {e}")

        res = []
        if tags_string:
            # Clean up potential leading/trailing quotes or brackets
            tags_string = tags_string.strip("[]'\"")
            res = [tag.strip() for tag in tags_string.split(',') if tag.strip()]

        res.extend(['cinemapersonifed', 'Cinema Personified', 'Cinema Personified ' + topic, topic])
        return res

if __name__ == "__main__":
    # Test run
    path = Logger.input("Enter path to markdown file: ").strip("'").strip('"')
    path = Path(path)
    topic, description = extract_topic_and_description(path)
    print(f"Generating tags for: {topic}")
    tags = YoutubeTagsGenerator().generate_tags(topic, description)
    print("\nGenerated Tags:", tags)
