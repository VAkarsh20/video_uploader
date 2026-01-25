import sys
from pathlib import Path
from tools.description_generator import DescriptionGenerator
from tools.email_description_uploader import EmailDescriptionUploader
from tools.google_photos_uploader import GooglePhotosUploader
from tools.youtube_uploader import YoutubeUploader
from utils import Logger, get_video_asset_paths


class VideoUploader:
    """
    Main orchestrator class to run video tools in sequence.

    Order:
    1. description_generator
    2. email_description_uploader
    3. google_photos_uploader
    4. youtube_uploader
    """

    def __init__(self):
        self.description_generator = DescriptionGenerator()
        self.email_uploader = EmailDescriptionUploader()
        self.google_photos_uploader = GooglePhotosUploader()
        self.youtube_uploader = YoutubeUploader()

    def run(self):
        """Runs the tools in the specified order."""
        Logger(log_file_path="automation.log")
        Logger.phase("Starting Orchestrated Video Upload")

        try:
            # 0. Discovery and Global Inputs
            # Get the folder once to share across tools
            video, cover, srt = get_video_asset_paths()
            if not video:
                Logger.info("Discovery cancelled. Exiting.")
                return

            folder_path = Path(video).parent
            topic = Logger.input("Enter the topic of the video: ")

            # 1. description_generator
            Logger.phase("Step 1: Running Description Generator...")
            description_file = self.description_generator.generate_description(
                topic=topic, srt_file=srt
            )

            if not description_file:
                Logger.error("Description generation failed. Aborting workflow.")
                return

            # 2. email_description_uploader
            Logger.phase("Step 2: Running Email Description Uploader...")
            self.email_uploader.email_description(file_path=Path(description_file))

            # 3. google_photos_uploader
            Logger.phase("Step 3: Running Google Photos Uploader...")
            self.google_photos_uploader.upload_to_google_photos(folder_path=folder_path)

            # 4. youtube_uploader
            # YoutubeUploader is still internal-discovery-heavy but we can pass the folder_path
            Logger.phase("Step 4: Running YouTube Uploader...")
            self.youtube_uploader.upload_video(folder_path=str(folder_path))

            Logger.phase("Orchestration Complete")
            Logger.success("All steps finished successfully!")

        except Exception as e:
            Logger.error(f"Orchestration failed: {e}")
            sys.exit(1)


if __name__ == "__main__":
    uploader = VideoUploader()
    uploader.run()
