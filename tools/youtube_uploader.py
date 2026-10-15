import os
import sys
import re
import mimetypes
from pathlib import Path
import googleapiclient.errors
from googleapiclient.http import MediaFileUpload
import time
from utils.filepath_utils import get_description_file

# Ensure project root is on sys.path so top-level packages (like `utils`) are importable
project_root = Path(__file__).resolve().parents[1]
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from utils.description_extractor import (
    extract_description_parts,
    extract_topic_and_description,
)
from utils import (
    MANUAL_YOUTUBE_TAGS,
    PLAYLIST_MAP,
    YoutubeTagsGenerator,
    YOUTUBE_DESCRIPTION,
    create_youtube_client,
    Logger,
)
from utils.filepath_utils import get_video_asset_paths


class YoutubeUploader:
    """
    Orchestrates the discovery and uploading of video assets to YouTube.
    """

    def __init__(
        self,
        scopes: list[str] = [
            "https://www.googleapis.com/auth/youtube.upload",
            "https://www.googleapis.com/auth/youtube.force-ssl",
        ],
    ):
        self.scopes = scopes

    def upload_video(
        self,
        video_file: str = None,
        cover_file: str = None,
        srt_file_path: str = None,
        description_file: str = None,
    ):
        """
        Main entry point for the uploader workflow.
        Discovers assets and initiates the upload.
        """
        Logger.phase("YouTube Upload")

        # 1. Discover video assets if not fully provided
        if not all([video_file, cover_file, srt_file_path]):
            video_file, cover_file, srt_file_path = get_video_asset_paths()

        # If the user chose to quit ('q'), exit the script gracefully
        if not video_file:
            sys.exit(0)

        Logger(log_file_path="automation.log")

        # 2. Get description assets
        topic, raw_description, title, youtube_description, description_path = (
            self.get_description_assets(description_file)
        )

        # Extract movie name: "Movie Name (yyyy-mm-dd).md" -> "Movie Name"
        movie_name_raw = description_path.name
        # Match pattern: {Movie Name} ({yyyy-mm-dd}).md
        match = re.search(r"^(.*?)\s\(\d{4}-\d{2}-\d{2}\)", movie_name_raw)
        if match:
            movie_name = match.group(1)
        else:
            # Fallback to stem if pattern doesn't match (strips extension)
            movie_name = description_path.stem

        # Validate/clean title for YouTube
        needs_prompt = False
        error_reason = ""
        if not title:
            needs_prompt = True
            error_reason = "empty"
        elif len(title) > 100 or "<" in title or ">" in title:
            needs_prompt = True
            error_reason = "too long (over 100 chars)" if len(title) > 100 else "contains invalid characters (< or >)"

        if needs_prompt:
            auto_title = ""
            if title:
                auto_title = title.replace("<", "").replace(">", "")
                if len(auto_title) > 100:
                    truncated = auto_title[:97]
                    last_space = truncated.rfind(" ")
                    if last_space > 50:
                        truncated = truncated[:last_space]
                    auto_title = truncated.strip() + "..."

            Logger.warning(f"Video title is {error_reason}.")
            if auto_title:
                Logger.info(f"Auto-truncated suggestion: '{auto_title}'")
                prompt_msg = "Press Enter to use suggestion, or type a custom title (max 100 chars):"
            else:
                prompt_msg = "Enter a video title (max 100 chars):"

            user_title = Logger.input(prompt_msg)
            if user_title:
                title = user_title
            elif auto_title:
                title = auto_title
            else:
                Logger.error("A video title is required to upload.")
                sys.exit(1)

            # Ensure final title is clean and doesn't exceed limit
            title = title.replace("<", "").replace(">", "")
            if len(title) > 100:
                title = title[:100]
                Logger.warning(f"Custom title truncated to 100 characters: '{title}'")

        tags = []
        if MANUAL_YOUTUBE_TAGS:
            tags = YoutubeTagsGenerator().generate_tags_manually(topic, raw_description)
        else:
            tags = YoutubeTagsGenerator().generate_tags(topic, raw_description)

        category = description_path.parent.name
        self.send_to_youtube(
            video_file=video_file,
            title=title,
            description=youtube_description,
            tags=tags,
            srt_file_path=srt_file_path,
            cover_file=cover_file,
            category=category,
        )

    def send_to_youtube(
        self,
        video_file,
        title,
        description,
        tags,
        srt_file_path,
        cover_file=None,
        category=None,
        category_id="1",
    ):
        """
        Interacts with the YouTube API to upload the video and metadata.
        """
        Logger.info(f"Preparing to upload: {video_file}")
        youtube = create_youtube_client(self.scopes)

        body = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": tags,
                "categoryId": category_id,
                "defaultLanguage": "en-US",  # Video Language: English (United States)
                "defaultAudioLanguage": "en-US",  # Video Language: English (United States)
            },
            "status": {
                "privacyStatus": "private",  # options: public, private, unlisted
                "selfDeclaredMadeForKids": False,
                "madeForKids": False,
                "embeddable": True,
                "license": "youtube",
                "publicStatsViewable": True,
                "containsSyntheticMedia": False,
            },
        }

        # Call the API's videos.insert method to create and upload the video
        insert_request = youtube.videos().insert(
            part="snippet,status",
            body=body,
            media_body=MediaFileUpload(video_file, chunksize=-1, resumable=True),
        )

        print(f"Uploading file: {video_file}...")
        response = None
        while response is None:
            status, response = insert_request.next_chunk()
            if status:
                print(f"Uploaded {int(status.progress() * 100)}%")

        video_id = response["id"]
        Logger.success(f"Upload Complete! Video ID: {video_id}")

        # Upload custom thumbnail if cover file is provided
        if cover_file and os.path.exists(cover_file):
            self.upload_thumbnail(youtube, video_id, cover_file)
        elif not cover_file:
            Logger.warning("Cover file not provided, skipping thumbnail upload.")
        else:
            Logger.warning(
                f"Cover file not found at '{cover_file}', skipping thumbnail upload."
            )

        # Add to playlist based on folder category
        playlist_id = PLAYLIST_MAP.get(category)
        if playlist_id:
            self.add_video_to_playlist(youtube, video_id, playlist_id)
        elif category:
            Logger.info(
                f"No playlist mapped for folder '{category}', skipping playlist addition."
            )

        # TODO: Debug Captions Issues
        # # Now upload the captions using the same 'youtube' client
        # if srt_file_path and os.path.exists(srt_file_path):
        #     self.upload_caption(youtube, video_id, srt_file_path)
        #     # Give YouTube a moment to register the new entry
        #     time.sleep(2)
        #     self.verify_caption_status(youtube, video_id)
        # else:
        #     Logger.warning(
        #         "SRT file path not provided or not found, skipping caption upload."
        #     )

    def get_description_assets(self, description_file: str = None):
        """
        Prompts user for description file and parses it.
        """
        if description_file:
            user_input = str(description_file)
        else:
            user_input = get_description_file()

        path = Path(user_input)
        topic, raw_description = extract_topic_and_description(path)
        description_parts = extract_description_parts(raw_description)

        # description_parts: [title, synopsis, thoughts, hashtags]
        title = description_parts[0]
        youtube_description = YOUTUBE_DESCRIPTION.format(
            synopsis=description_parts[1],
            thoughts=description_parts[2],
            hashtags=description_parts[3],
        )

        return topic, raw_description, title, youtube_description, path

    def upload_caption(self, youtube, video_id, srt_file_path):
        """Uploads an SRT file as a caption track for the specified video."""
        Logger.info(f"Uploading captions for video ID: {video_id}...")

        body = {
            "snippet": {
                "videoId": video_id,
                "language": "en-US",
                "name": "English (United States)",
                "isDefault": True,
            }
        }

        insert_request = youtube.captions().insert(
            part="snippet",
            body=body,
            media_body=MediaFileUpload(
                srt_file_path, mimetype="application/octet-stream"
            ),
            sync=False,
        )

        response = insert_request.execute()
        Logger.success(f"Captions uploaded! Status: {response['snippet']['status']}")

    def verify_caption_status(self, youtube, video_id):
        """Fetches the list of captions for a video and prints their current status."""
        try:
            request = youtube.captions().list(part="snippet", videoId=video_id)
            response = request.execute()
            Logger.info(f"Checking caption registry for Video ID: {video_id}...")

            items = response.get("items", [])
            if not items:
                Logger.warning("No caption tracks found in the registry yet.")
                return

            for item in items:
                name = item["snippet"]["name"]
                lang = item["snippet"]["language"]
                status = item["snippet"]["status"]
                track_kind = item["snippet"].get("trackKind", "standard")

                Logger.success(f"Track Found: '{name}' [{lang}]")
                print(f"      └─ Status: {status} | Type: {track_kind}")

        except Exception as e:
            Logger.error(f"Could not verify captions: {e}", exc_info=True)

    def upload_thumbnail(self, youtube, video_id: str, cover_file: str):
        """Uploads an image file as a custom thumbnail for the specified video."""
        Logger.info(f"Uploading thumbnail: {cover_file}...")
        try:
            mimetype, _ = mimetypes.guess_type(cover_file)
            if not mimetype:
                mimetype = "image/jpeg"

            insert_request = youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(cover_file, mimetype=mimetype),
            )
            response = insert_request.execute()
            Logger.success("Thumbnail successfully uploaded!")
            return response
        except Exception as e:
            Logger.error(f"Could not upload thumbnail: {e}")

    def add_video_to_playlist(self, youtube, video_id: str, playlist_id: str):
        """Adds an uploaded video to the specified YouTube playlist."""
        Logger.info(f"Adding video {video_id} to playlist {playlist_id}...")
        try:
            request = youtube.playlistItems().insert(
                part="snippet",
                body={
                    "snippet": {
                        "playlistId": playlist_id,
                        "resourceId": {
                            "kind": "youtube#video",
                            "videoId": video_id,
                        },
                    }
                },
            )
            response = request.execute()
            Logger.success(
                f"Video successfully added to playlist! (Item ID: {response.get('id')})"
            )
            return response
        except Exception as e:
            Logger.error(f"Could not add video to playlist: {e}")


if __name__ == "__main__":
    YoutubeUploader().upload_video()
