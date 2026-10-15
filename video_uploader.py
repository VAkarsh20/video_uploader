import argparse
import sys
from pathlib import Path
from tools.description_generator import DescriptionGenerator
from tools.email_description_uploader import EmailDescriptionUploader
from tools.google_photos_uploader import GooglePhotosUploader
from tools.youtube_uploader import YoutubeUploader
from utils import (
    Logger,
    USE_ANTIGRAVITY_FOR_DESCRIPTION_GENERATION,
    get_video_asset_paths,
    get_description_file,
)


class VideoUploader:
    """
    Main orchestrator class to run video tools in sequence or individually.

    Stages:
    1. generate_description
    2. email_description
    3. google_photos_upload
    4. youtube_upload
    """

    def __init__(self):
        self.description_generator = DescriptionGenerator()
        self.email_uploader = EmailDescriptionUploader()
        self.google_photos_uploader = GooglePhotosUploader()
        self.youtube_uploader = YoutubeUploader()

    def run_all(self):
        """Runs the full sequential workflow."""
        Logger.phase("Starting Full Video Workflow")

        # 0. Discovery and Global Inputs
        video, cover, srt = get_video_asset_paths()
        if not video:
            return
        topic = Logger.input("Enter the topic of the video: ")

        # 1. generate_description
        if USE_ANTIGRAVITY_FOR_DESCRIPTION_GENERATION:
            description_file = self.description_generator.generate_description_with_antigravity(
                topic=topic, srt_file=srt
            )
        else:
            description_file = self.description_generator.generate_description(
                topic=topic, srt_file=srt
            )
        if not description_file:
            return
        description_file = get_description_file()

        check = Logger.input(
            "Check the proofread output on the description file. Press Enter to continue (or type 'esc' to leave): "
        )
        if check.lower() in ["esc", "exit", "quit"]:
            Logger.info("User exited the flow.")
            return

        # 2. email_description
        self.email_description(description_file)

        # 3. google_photos_upload
        self.google_photos_upload(cover, video)

        # 4. youtube_upload
        self.youtube_upload(video, cover, srt, description_file)

        Logger.phase("Orchestration Complete")
        Logger.success("All steps finished successfully!")

    def generate_description(self):
        """Stage 1: AI Prompt Generation."""
        if USE_ANTIGRAVITY_FOR_DESCRIPTION_GENERATION:
            return self.description_generator.generate_description_with_antigravity()
        else:
            return self.description_generator.generate_description()

    def email_description(self, file_path=None):
        """Stage 2: Deliver via Email."""
        self.email_uploader.email_description(file_path=file_path)

    def google_photos_upload(self, cover=None, video=None):
        """Stage 3: Cloud Backup."""
        self.google_photos_uploader.upload_to_google_photos(cover=cover, video=video)

    def youtube_upload(self, video=None, cover=None, srt=None, description_file=None):
        """Stage 4: YouTube Deployment."""
        self.youtube_uploader.upload_video(
            video_file=video,
            cover_file=cover,
            srt_file_path=srt,
            description_file=description_file,
        )

    def run_upload_group(self):
        """Composite Stage: Email + Photos + YouTube."""
        Logger.phase("Starting Upload Bundle (Stages 2-4)")

        # Discover assets once if not provided
        video, cover, srt = get_video_asset_paths()
        if not video:
            return

        description_file = get_description_file()
        if not description_file:
             Logger.info("Exiting workflow.")
             return

        # We'll need a description file for Email/YouTube
        # The email_uploader and youtube_uploader will prompt for it if not provided
        self.email_description(description_file)
        self.google_photos_upload(cover, video)
        self.youtube_upload(video, cover, srt, description_file)

        Logger.success("Upload bundle complete!")


def main():
    parser = argparse.ArgumentParser(
        description="Orchestrator for the Video Uploader Tools"
    )
    parser.add_argument(
        "stage",
        nargs="?",
        choices=[
            "generate_description",
            "email_description",
            "google_photos_upload",
            "youtube_upload",
            "upload",
        ],
        help="Specific stage to run. If omitted, runs the full sequence.",
    )

    args = parser.parse_args()
    uploader = VideoUploader()
    Logger(log_file_path="automation.log")

    try:
        if not args.stage:
            uploader.run_all()
        elif args.stage == "generate_description":
            uploader.generate_description()
        elif args.stage == "email_description":
            uploader.email_description()
        elif args.stage == "google_photos_upload":
            uploader.google_photos_upload()
        elif args.stage == "youtube_upload":
            uploader.youtube_upload()
        elif args.stage == "upload":
            uploader.run_upload_group()

    except KeyboardInterrupt:
        print("\nInterrupted by user.")
        sys.exit(1)
    except Exception as e:
        Logger.error(f"FATAL: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
