import os
import sys
from pathlib import Path
import yaml

# Fix imports for running as a script from the project root
repo_root = str(Path(__file__).resolve().parents[1])
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)

from .logger import Logger

# Assuming your Logger class is in a file named logger_file.py
# from logger_file import Logger


def retrieve_video_asset_paths(folder_path):
    """
    Scans a folder for specific video, image, and transcript extensions and sends their paths
    """
    base_dir = Path(folder_path)

    if not base_dir.is_dir():
        raise ValueError(f"Path is not a directory: {folder_path}")

    video = None
    cover = None
    transcript = None

    # Iterate through files in the directory
    for file in base_dir.iterdir():
        if file.is_file():
            ext = file.suffix.lower()
            if ext == ".mov":
                video = str(file)
            elif ext == ".jpg":
                cover = str(file)
            elif ext == ".srt":
                transcript = str(file)

    # Validate that we found all three required components
    if not all([video, cover, transcript]):
        missing = []
        if not video:
            missing.append(".mov")
        if not cover:
            missing.append(".jpg")
        if not transcript:
            missing.append(".srt")
        raise FileNotFoundError(f"Missing assets: {', '.join(missing)}")

    return video, cover, transcript


def get_video_asset_paths(folder_path: str = None) -> tuple[str, str, str]:
    """
    Interactively prompts the user for a directory path and validates video assets.

    This function runs a loop that captures user input, cleans potential formatting
    artifacts (like quotes from drag-and-drop), and calls `retrieve_video_assets`
    to verify the existence of a .mov, .jpg, and .srt file.

    It uses the custom Logger class to provide colored terminal feedback and
    persistent logging to 'automation.log'.
    """
    # 1. Initialize your custom logger
    Logger(log_file_path="automation.log")

    Logger.phase("Video Asset Discovery")

    if folder_path:
        Logger.info(f"Direct folder path provided: {folder_path}")
        video, cover, transcript = retrieve_video_asset_paths(folder_path)
        Logger.info(f"Video Path: {video}")
        Logger.info(f"Cover Path: {cover}")
        Logger.info(f"Transcript Path: {transcript}")
        Logger.success("All required assets located successfully.")
        return video, cover, transcript

    # Check for most recent folder first
    recent_folder = get_most_recent_video_folder()
    if recent_folder:
        confirm = Logger.input(f"Is this the folder you want?\n  \'{recent_folder}\'(y/n): ")
        if confirm.lower() == "y":
            try:
                Logger.info(f"Scanning directory: {recent_folder}")
                video, cover, transcript = retrieve_video_asset_paths(recent_folder)

                Logger.info(f"Video Path: {video}")
                Logger.info(f"Cover Path: {cover}")
                Logger.info(f"Transcript Path: {transcript}")
                Logger.success("All required assets located successfully.")

                return video, cover, transcript
            except Exception as e:
                Logger.error(f"Error retrieving assets from recent folder: {e}")

    while True:
        try:
            # Get user input with your class's color formatting
            user_input = Logger.input("Enter video folder path to upload (or 'q' to quit): ")

            if user_input.lower() in ["q", "quit"]:
                Logger.info("Exiting workflow.")
                break

            Logger.info(f"Scanning directory: {user_input}")

            # Attempt to retrieve paths
            video, cover, transcript = retrieve_video_asset_paths(user_input)

            # Log successes using your class methods
            Logger.info(f"Video Path: {video}")
            Logger.info(f"Cover Path: {cover}")
            Logger.info(f"Transcript Path: {transcript}")
            Logger.success("All required assets located successfully.")

            return video, cover, transcript

        except ValueError as ve:
            Logger.error(f"Invalid Path: {ve}")
        except FileNotFoundError as fnf:
            Logger.error(fnf)
        except KeyboardInterrupt:
            print()  # Clean newline after ^C
            Logger.warning("Process interrupted by user.")
            break
        except Exception as e:
            Logger.error(f"Unexpected error: {e}", exc_info=True)


def get_most_recent_video_folder() -> str | None:
    """Finds the most recently modified video folder in CapCut directory.

    Returns:
        The full path of the most recent folder, or None if not found.
    """
    yml_path = os.path.join(repo_root, "filepaths.yml")
    capcut_dir = None
    
    if os.path.exists(yml_path):
        with open(yml_path, "r") as f:
            config = yaml.safe_load(f)
            capcut_dir = config.get("capcut_dir")

    if not capcut_dir or not os.path.exists(capcut_dir):
        Logger.warning(f"CapCut directory not found or not specified in {yml_path}")
        return None

    # List all subdirectories, excluding "User Data"
    subdirs = [
        os.path.join(capcut_dir, d)
        for d in os.listdir(capcut_dir)
        if os.path.isdir(os.path.join(capcut_dir, d)) and d != "User Data"
    ]

    if not subdirs:
        Logger.warning(f"No folders found in {capcut_dir}")
        return None

    # Sort by modification time (most recent first)
    most_recent = max(subdirs, key=os.path.getmtime)
    return most_recent


def get_most_recent_files(directory: str, n: int = 3) -> list[str]:
    """Return the most recently modified files in `directory` (recursively).

    Args:
        directory: Path to scan for files.
        n: Number of recent files to return (default 3).

    Returns:
        List of absolute file paths (may be shorter than `n` if not enough files).
    """
    # If the directory doesn't exist, warn and return an empty list
    if not os.path.exists(directory):
        Logger.warning(f"Directory '{directory}' does not exist.")
        return []

    # Recursively gather all files, excluding directories and hidden files
    files = []
    for root, _, filenames in os.walk(directory):
        for f in filenames:
            if not f.startswith("."):
                files.append(os.path.join(root, f))

    # Sort by modification time (most recent first) and return the top `n`
    files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
    return files[:n]


def get_description_file() -> Path | None:
    """
    Interactively prompts the user to select the description file.

    It checks for the most recent file in 'shorts_descriptions' and asks the user
    if they want to use it. If not, it prompts for a file path.
    """
    recent_description = get_most_recent_files("shorts_descriptions", n=1)

    if recent_description:
        recent_file = Path(recent_description[0])
        confirm = Logger.input(
            f"Use the most recent description file?\n  '{recent_file.name}' (y/n): "
        )
        if confirm.lower() == "y":
            return recent_file

    user_input = (
        Logger.input(
            "Enter the path to the description file (or 'q' to quit): "
        )
        .strip()
        .strip("'")
        .strip('"')
    )

    if user_input.lower() in ["q", "quit", ""]:
        return None

    return Path(user_input)


if __name__ == "__main__":
    get_video_asset_paths()
