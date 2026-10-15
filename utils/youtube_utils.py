import os
import google_auth_oauthlib.flow
import googleapiclient.discovery
from .logger import Logger

YOUTUBE_DESCRIPTION = """{synopsis}

🔴 Subscribe for more film content: https://www.youtube.com/@cinemapersonified?sub_confirmation=1

{thoughts}

-----------------------------------------------------------------------------------------------
What to watch next:

👉This year's SXSW Vlog: https://youtu.be/QyEm-dZ7NM8

👉My Oscars 2026 Predictions: https://youtu.be/in9InwLroiQ

👉My movie reviews: https://www.youtube.com/playlist?list=PLmxNHveyzkrTS6MaCvNNp3rCk4h_fn42C

-----------------------------------------------------------------------------------------------
Where else to find @cinemapersonified⁠⁠⁠:

Instagram: https://www.instagram.com/cinemapersonified/

TikTok: https://www.tiktok.com/@cinemapersonified

Letterboxd: https://letterboxd.com/akarshv/

IMDb: https://m.imdb.com/user/ur82414298/

Medium: https://cinemapersonified.medium.com/

-----------------------------------------------------------------------------------------------
Copyright Disclaimer under section 107 of the Copyright Act 1976, allowance is made for “fair use” for purposes such as criticism, comment, news reporting, teaching, scholarship, education and research. Fair use is a use permitted by copyright statute that might otherwise be infringing. Non-profit, educational or personal use tips the balance in favor of fair use.

-----------------------------------------------------------------------------------------------
{hashtags}
"""

PLAYLIST_MAP = {
    "reviews": "PLmxNHveyzkrTS6MaCvNNp3rCk4h_fn42C",
    "trailer_reactions": "PLf8RxMG8LrJI",
    "awards_season": "PLmxNHveyzkrQIQaHS9SG_1ykgtJAuAtVb",
}


def create_youtube_client(scopes: list[str]):
    """
    Creates and returns a YouTube API client using OAuth2.
    """
    os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"
    api_service_name = "youtube"
    api_version = "v3"
    client_secrets_file = "client_secrets.json"

    # Get credentials and create an API client
    flow = google_auth_oauthlib.flow.InstalledAppFlow.from_client_secrets_file(
        client_secrets_file, scopes
    )
    credentials = flow.run_local_server(port=0)
    Logger.info("YouTube client created via OAuth flow.")
    return googleapiclient.discovery.build(
        api_service_name, api_version, credentials=credentials
    )
