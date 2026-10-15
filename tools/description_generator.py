import os
import re
from datetime import datetime
from typing import Any, List

import sys
from pathlib import Path

# Fix imports for running as a script from the project root
repo_root = str(Path(__file__).resolve().parents[1])
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

from utils import (
    Logger,
    USE_ANTIGRAVITY_FOR_DESCRIPTION_GENERATION,
    call_gemini,
    create_gemini_chat,
    create_gemini_client,
    GEMINI_GENERATE_DESCRIPTION_PROMPT,
    GEMINI_PROOFREAD_DESCRIPTION_PROMPT,
    get_most_recent_files,
)

from utils import get_most_recent_video_folder
import argparse
import subprocess
from getkey import getkey, keys


def copy_to_clipboard(text: str) -> bool:
    """Copies text to the system clipboard using pyperclip or macOS pbcopy."""
    try:
        import pyperclip
        pyperclip.copy(text)
        return True
    except Exception:
        pass

    try:
        process = subprocess.Popen(["pbcopy"], stdin=subprocess.PIPE, close_fds=True)
        process.communicate(input=text.encode("utf-8"))
        return True
    except Exception as e:
        Logger.error(f"Failed to copy to clipboard: {e}")
        return False


class DescriptionGenerator:
    """Encapsulates prompt construction, sending, filename management, and saving.

    Intended to replace the previous module-level helper functions.
    """

    def __init__(self, client: Any = None, chat: Any = None, descriptions_dir: str = "shorts_descriptions"):
        """Create a DescriptionGenerator.

        Args:
            client: Optional Gemini/GenAI client instance used for any direct client
                interactions (not required for chat-based flows).
            chat: Optional chat session object. If provided, `send_prompt` will use it.
            descriptions_dir: Path to a directory containing example caption files used
                for few-shot prompt construction.
        """
        self.client = client
        self.chat = chat
        self.descriptions_dir = descriptions_dir

    def generate_description(self, topic: str = None, srt_file: str = None) -> str | None:
        """
        Orchestrates the full video description generation flow.

        Args:
            topic: Optional topic string. If not provided, prompts the user.
            srt_file: Optional path to the SRT file. If not provided, prompts the user.

        This method handles the high-level logic:
        1. Parameter discovery or interactive input.
        2. Initial Gemini prompt generation and call (Phase 1).
        3. Interactive user pause for review.
        4. Final proofreading and refinement (Phase 2).
        5. File management and persistent logging.
        """
        # Setup persistent logging
        log_file = "automation_debug.log"
        Logger(log_file_path=log_file)

        # 1. Parameter discovery or interactive input
        if not topic:
            topic = Logger.input("Enter the topic of the video: ")
        if not srt_file:
            srt_file = Logger.input("Enter the path to the SRT file: ")

        print("\nWhich type of video are you making:")
        print(" 1. Movie Review (This goes to reviews/)")
        print(" 2. Trailer Reactions (this goes to trailer_reactions/)")
        print(" 3. Awards Season (this goes to awards_season/)")
        print(" 4. Rankings (this goes to rankings/)")
        print(" 5. Miscellaneous (this goes to miscellaneous/)")
        choice = Logger.input("Enter category number: ").strip()
        category_map = {
            "1": "reviews",
            "2": "trailer_reactions",
            "3": "awards_season",
            "4": "rankings",
            "5": "miscellaneous"
        }
        category = category_map.get(choice, "unsorted")
        self.descriptions_dir = os.path.join("shorts_descriptions", category)

        # Initialize the AI Session (if not already provided)
        if not self.client:
            self.client = create_gemini_client()
        if not self.chat:
            self.chat = create_gemini_chat(self.client)

        # Prep data
        prompt = self.generate_prompt(topic, srt_file)
        filename = self.get_filename(topic)

        # PHASE 1: Generate initial ideas
        if prompt:
            description = self.send_prompt_to_gemini(prompt, "Calling Gemini for Ideas")
            if description:
                self.save_output(filename, description)
            else:
                return
        else:
            return

        # INTERACTIVE STEP: Pause for user review before proofreading
        print(
            f"{Logger.WARNING}[INPUT]{Logger.ENDC} Create Description. Hit any key to send to Gemini or ESC to end... "
        )
        key = getkey()
        if key == keys.ESC:
            Logger.info("ESC detected. Ending flow.")
            return

        # PHASE 2: Proofreading
        # Because we use the 'chat' object, Gemini already knows the previous 'description'
        try:
            description = Path(filename).read_text(encoding="utf-8").strip()
        except Exception as e:
            Logger.error(f"Failed to read description from {filename}: {e}")
            description = ""
        proofread_prompt = GEMINI_PROOFREAD_DESCRIPTION_PROMPT.format(caption=description)
        if proofread_prompt:
            proofread_description = self.send_prompt_to_gemini(
                proofread_prompt, "Calling Gemini for Proofreading"
            )

            if proofread_description:
                self.save_output(filename, proofread_description)
            else:
                Logger.error("Failed to get proofread description from Gemini.")

        return filename

    def generate_description_with_antigravity(self, topic: str = None, srt_file: str = None) -> str | None:
        """
        Orchestrates prompt generation for Antigravity, copying the prompt with target file to clipboard.
        """
        log_file = "automation_debug.log"
        Logger(log_file_path=log_file)

        # 1. Parameter discovery or interactive input
        if not topic:
            topic = Logger.input("Enter the topic of the video: ")
        if not srt_file:
            srt_file = Logger.input("Enter the path to the SRT file: ")

        print("\nWhich type of video are you making:")
        print(" 1. Movie Review (This goes to reviews/)")
        print(" 2. Trailer Reactions (this goes to trailer_reactions/)")
        print(" 3. Awards Season (this goes to awards_season/)")
        print(" 4. Rankings (this goes to rankings/)")
        print(" 5. Miscellaneous (this goes to miscellaneous/)")
        choice = Logger.input("Enter category number: ").strip()
        category_map = {
            "1": "reviews",
            "2": "trailer_reactions",
            "3": "awards_season",
            "4": "rankings",
            "5": "miscellaneous",
        }
        category = category_map.get(choice, "unsorted")
        self.descriptions_dir = os.path.join("shorts_descriptions", category)

        # Prep data
        filename = self.get_filename(topic)
        prompt = self.generate_prompt(topic, srt_file)
        if not prompt:
            return None

        # Prepend TARGET FILE: <filename> (Method 2)
        antigravity_prompt = f"TARGET FILE: {filename}\n\n{prompt.strip()}"

        # Copy to clipboard
        copied = copy_to_clipboard(antigravity_prompt)
        if copied:
            Logger.success("Prompt copied to clipboard successfully!")
        else:
            Logger.warning("Could not automatically copy to clipboard. Please copy manually.")

        print(
            f"\n{Logger.SUCCESS}[SUCCESS]{Logger.ENDC} Prompt ready for Antigravity!\n"
            f"  1. Paste the prompt into Antigravity to generate your caption options.\n"
            f"  2. In Antigravity, use 'Grade this: <draft>' to proofread, and 'Send to file:' to save it.\n"
            f"  Target File: {filename}\n"
        )

        confirm = Logger.input(
            "Once you have generated and saved the caption to the file using Antigravity, press Enter to continue (or type 'esc' to cancel): "
        )
        if confirm.strip().lower() in ["esc", "exit", "quit"]:
            Logger.info("User cancelled the flow.")
            return None

        return filename

    def generate_prompt(self, topic: str, srt_file_path: str) -> str | None:
        """Build the final Gemini prompt using the transcript and example captions.

        Args:
            topic: The video/topic name used in the prompt.
            srt_file_path: Path to the SRT transcript file to include.

        Returns:
            The rendered prompt string ready to send to Gemini, or None on error.
        """
        Logger.phase("Prompt Generation")

        # 1. Read the video transcript from the provided SRT file
        try:
            Logger.info(f"Reading transcript from: {srt_file_path}")
            with open(srt_file_path, "r") as f:
                transcript = f.read()
        except FileNotFoundError:
            Logger.error(f"Transcript file not found: {srt_file_path}")
            return None

        # 2. Ask user for 3 example caption file names
        recent = get_most_recent_files("shorts_descriptions", n=5)
        if recent:
            print("\nRecent description files (for reference):")
            for r in recent:
                print(f"  {r}")
            print()

        caption_files = []
        for i in range(1, 4):
            while True:
                path_input = Logger.input(f"Enter path for example caption file {i}: ").strip().strip("'").strip('"')
                if not path_input:
                    Logger.warning("Path cannot be empty. Please enter a valid file path.")
                    continue
                if not os.path.exists(path_input):
                    Logger.warning(f"File not found: '{path_input}'. Please try again.")
                    continue
                caption_files.append(path_input)
                break

        captions = []
        titles = []  # New list for titles

        # Regex to match " (YYYY-MM-DD)" at the end of the string
        # \s* matches optional whitespace
        # \(\d{4}-\d{2}-\d{2}\) matches (four digits-two digits-two digits)
        date_pattern = r"\s*\(\d{4}-\d{2}-\d{2}\)$"

        for i, caption_file in enumerate(caption_files):
            try:
                with open(caption_file, "r") as f:
                    captions.append(f.read())
                    # Extract filename without extension
                    base_filename = os.path.basename(caption_file)
                    title = os.path.splitext(base_filename)[0]

                    # Clean the title using the date regex
                    title = re.sub(date_pattern, "", title).strip()
                    titles.append(title)
                    Logger.info(f"Loaded example {i+1}: {title}")
            except Exception as e:
                Logger.warning(f"Could not read {caption_file}: {e}")

        # Ensure we have 3 slots filled (even if empty) to avoid .format() errors
        if len(captions) < 3:
            Logger.warning(f"Only {len(captions)} examples found. Padding remaining slots.")
            captions.extend(["[No example provided]"] * (3 - len(captions)))
            titles.extend(["[No Title Provided]"] * (3 - len(titles)))  # Pad titles as well

        # 3. Inject variables into the master prompt template
        try:
            current_date = datetime.now().strftime("%A, %B %d, %Y")
            final_prompt = GEMINI_GENERATE_DESCRIPTION_PROMPT.format(
                date=current_date,
                topic=topic,
                transcript=transcript,
                caption1=captions[0],
                caption2=captions[1],
                caption3=captions[2],
                title1=titles[0],
                title2=titles[1],
                title3=titles[2],
            )
            Logger.success("Gemini prompt generated successfully.")
            return final_prompt
        except KeyError as e:
            Logger.error(f"Formatting error: Missing key in prompt template: {e}")
            return None

    def send_prompt_to_gemini(self, prompt: str, phase: str) -> str | None:
        """Send `prompt` to Gemini using the configured chat session to generate a description.

        Args:
            prompt: Fully rendered prompt text.
            phase: Short label used for logging (e.g., 'Calling Gemini for Ideas').

        Returns:
            The textual response from Gemini or None on error.
        """
        Logger.phase(phase)
        try:
            Logger.info("Sending prompt to Gemini...")
            # Use the chat object so Gemini retains conversation state between calls
            response = call_gemini(prompt, self.chat)
            Logger.success("Received response from Gemini.")
            return response.text
        except Exception as e:
            Logger.error(f"An error occurred with the Gemini API: {e}")
            return None

    def get_filename(self, topic: str) -> str:
        """Generate a safe filename for the topic with today's date.

        Args:
            topic: The user-visible topic/title for the file.

        Returns:
            A filename like 'Topic Name (YYYY-MM-DD).md'. Illegal filename characters
            are stripped.
        """
        # Generates a filename: 'Topic Name (YYYY-MM-DD).md'.
        # Cleans illegal characters while preserving spaces.
        date_str = datetime.now().strftime("%Y-%m-%d")
        # Remove chars that are illegal in Windows/macOS filenames
        safe_topic = re.sub(r'[\\/*?:"<>|]', "", topic).strip()
        filename = f"{safe_topic} ({date_str}).md"
        return os.path.join(self.descriptions_dir, filename)

    def save_output(self, file_path: str, description: str) -> None:
        """Append Gemini `description` to the file at `file_path`.

        The method handles directory creation if needed and appends content.
        """
        try:
            # Appends the Gemini output to the Markdown file. Using 'a' (append)
            # to preserve the 'Ideas' and 'Proofreading' phases in one file.
            with open(file_path, "a", encoding="utf-8") as md_file:
                md_file.write(f"\n\n---\n\n{description}")
            Logger.success(f"File updated: {file_path}")
        except Exception as e:
            Logger.error(f"Could not save file: {e}")


if __name__ == "__main__":
    if USE_ANTIGRAVITY_FOR_DESCRIPTION_GENERATION:
        DescriptionGenerator().generate_description_with_antigravity()
    else:
        DescriptionGenerator().generate_description()
