import os
import sys
import pickle
import requests
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

# Simplified Import Logic
try:
    from utils import Logger
except ImportError:
    repo_root = Path(__file__).resolve().parents[1]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    from utils import Logger


class GooglePhotosUploader:
    """
    Handles the authentication and uploading of media to Google Photos.
    """

    def __init__(
        self,
        scopes: list[str] = [
            "https://www.googleapis.com/auth/photoslibrary.appendonly"
        ],
    ):
        self.scopes = scopes
        self.creds = None

    def upload_to_google_photos(
        self, cover: str | Path | None = None, video: str | Path | None = None
    ):
        """
        Orchestrates the discovery and upload process.
        """
        # 1. Gather Inputs
        files_to_upload = []

        if cover and video:
            files_to_upload = [Path(cover), Path(video)]
        elif cover or video:
            # One specified, ask for other
            if not cover:
                user_input = Logger.input(
                    "Enter path for Cover Image (or 'q' to quit): "
                ).strip("'\"")
                if user_input.lower() in ["q", "quit"]:
                    return
                cover = Path(user_input)
            if not video:
                user_input = Logger.input(
                    "Enter path for 4k Video (or 'q' to quit): "
                ).strip("'\"")
                if user_input.lower() in ["q", "quit"]:
                    return
                video = Path(user_input)
            files_to_upload = [Path(cover), Path(video)]
        else:
            # Neither specified, ask for folder
            folder_input = Logger.input(
                "Enter path for folder (containing 1 jpg and 1 mov) or press Enter to specify files manually: "
            ).strip("'\"")

            if folder_input:
                folder_path = Path(folder_input)
                if folder_path.exists() and folder_path.is_dir():
                    # Glob for files (checking both cases for safety)
                    jpgs = list(folder_path.glob("*.jpg")) + list(
                        folder_path.glob("*.JPG")
                    )
                    movs = list(folder_path.glob("*.mov")) + list(
                        folder_path.glob("*.MOV")
                    )

                    # De-duplicate in case of case-insensitive filesystem overlap
                    jpgs = list(set(jpgs))
                    movs = list(set(movs))

                    if len(jpgs) == 1 and len(movs) == 1:
                        files_to_upload = [jpgs[0], movs[0]]
                        Logger.success(
                            f"Found files in folder:\n  Image: {jpgs[0].name}\n  Video: {movs[0].name}"
                        )
                    else:
                        Logger.warning(
                            f"Folder must contain exactly 1 jpg and 1 mov. Found {len(jpgs)} jpgs and {len(movs)} movs."
                        )
                elif folder_path.exists():
                    Logger.error("Path exists but is not a directory.")
                else:
                    Logger.error("Folder path does not exist.")

        if not files_to_upload:
            inputs = [("Cover Image", "image"), ("4k Video", "video")]
            for label, _ in inputs:
                user_input = (
                    Logger.input(f"Enter path for {label} (or 'q' to quit): ")
                    .strip("'")
                    .strip('"')
                )

                if user_input.lower() in ["q", "quit"]:
                    return

                p = Path(user_input)
                if not p.exists():
                    Logger.error(f"File not found: {p}")
                    return
                files_to_upload.append(p)

        # 2. Authenticate and Process
        try:
            Logger.phase("Starting Google Photos Upload")
            creds = self.get_service()

            tokens_to_finalize = []
            for p in files_to_upload:
                token = self.upload_file(creds, p)
                tokens_to_finalize.append((token, f"Uploaded via Automation: {p.name}"))
                Logger.success(f"Upload token received for {p.name}")

            # 3. Finalize
            self.finalize_items(creds, tokens_to_finalize)
            Logger.success("Both items are now visible in your Google Photos library!")

        except Exception as e:
            Logger.error(f"Google Photos Error: {e}")

    def get_service(self):
        """Authenticates the user and returns credentials."""
        if self.creds and self.creds.valid:
            return self.creds

        creds = None
        if os.path.exists("token.pickle"):
            with open("token.pickle", "rb") as token:
                creds = pickle.load(token)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception:
                    # Token is invalid (e.g. revoked or expired refresh token), so we delete it and re-auth
                    Logger.warning("Refresh token is invalid. Re-authenticating...")
                    os.remove("token.pickle")
                    creds = None

            if not creds:
                flow = InstalledAppFlow.from_client_secrets_file(
                    "/Users/akarshv/Desktop/personal_repos/movies/video_uploader/client_secrets.json",
                    self.scopes,
                )
                creds = flow.run_local_server(port=0)
            with open("token.pickle", "wb") as token:
                pickle.dump(creds, token)

        self.creds = creds
        return self.creds

    def upload_file(self, creds, file_path: Path):
        """Uploads file bytes and returns the upload token."""
        Logger.info(f"Uploading {file_path.suffix.upper()}: {file_path.name}...")

        upload_url = "https://photoslibrary.googleapis.com/v1/uploads"
        headers = {
            "Authorization": f"Bearer {creds.token}",
            "Content-Type": "application/octet-stream",
            "X-Goog-Upload-File-Name": file_path.name,
            "X-Goog-Upload-Protocol": "raw",
        }

        # Using a context manager for the file to handle large 4k video streaming
        with open(file_path, "rb") as f:
            response = requests.post(upload_url, headers=headers, data=f, timeout=None)

        if response.status_code == 200:
            return response.content.decode("utf-8")
        else:
            raise RuntimeError(
                f"Upload failed ({response.status_code}): {response.text}"
            )

    def finalize_items(self, creds, tokens_with_descriptions):
        """Batches the tokens into the Google Photos Library."""
        url = "https://photoslibrary.googleapis.com/v1/mediaItems:batchCreate"
        headers = {
            "Authorization": f"Bearer {creds.token}",
            "Content-Type": "application/json",
        }

        new_media_items = [
            {"description": desc, "simpleMediaItem": {"uploadToken": token}}
            for token, desc in tokens_with_descriptions
        ]

        payload = {"newMediaItems": new_media_items}
        response = requests.post(url, headers=headers, json=payload)
        return response.json()

    


if __name__ == "__main__":
    GooglePhotosUploader().upload_to_google_photos()
