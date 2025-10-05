import os
import pickle
from typing import List, Dict, Optional
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

class YouTubeClient:
    def __init__(self, credentials_file: str = "client_secrets.json"):
        self.credentials_file = credentials_file
        self.token_file = "token.pickle"
        self.scopes = ["https://www.googleapis.com/auth/youtube"]
        self.youtube = None
        self._authenticate()

    def _authenticate(self):
        """Authenticate with YouTube API using OAuth2"""
        creds = None

        # Load existing token if available
        if os.path.exists(self.token_file):
            with open(self.token_file, 'rb') as token:
                creds = pickle.load(token)

        # If no valid credentials, get new ones
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_file):
                    raise FileNotFoundError(
                        f"Credentials file '{self.credentials_file}' not found. "
                        "Please download OAuth2 credentials from Google Cloud Console."
                    )

                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file, self.scopes
                )
                creds = flow.run_local_server(port=0)

            # Save credentials for next run
            with open(self.token_file, 'wb') as token:
                pickle.dump(creds, token)

        self.youtube = build('youtube', 'v3', credentials=creds)

    def get_watch_later_playlist_id(self) -> str:
        """Get the Watch Later playlist ID for the authenticated user"""
        request = self.youtube.channels().list(
            part="contentDetails",
            mine=True
        )
        response = request.execute()

        if not response['items']:
            raise Exception("No channel found for authenticated user")

        related_playlists = response['items'][0]['contentDetails']['relatedPlaylists']

        if 'watchLater' not in related_playlists:
            raise Exception("Watch Later playlist not accessible. This might be due to privacy settings or API limitations. Try using a different playlist ID.")

        return related_playlists['watchLater']

    def get_playlist_videos(self, playlist_id: str, max_results: int = 50) -> List[Dict]:
        """Get videos from a playlist with their metadata"""
        videos = []
        next_page_token = None

        while len(videos) < max_results:
            request = self.youtube.playlistItems().list(
                part="snippet,contentDetails",
                playlistId=playlist_id,
                maxResults=min(50, max_results - len(videos)),
                pageToken=next_page_token
            )
            response = request.execute()

            for item in response['items']:
                video_info = {
                    'video_id': item['contentDetails']['videoId'],
                    'title': item['snippet']['title'],
                    'description': item['snippet']['description'],
                    'channel_title': item['snippet']['channelTitle'],
                    'published_at': item['snippet']['publishedAt'],
                    'playlist_item_id': item['id']
                }
                videos.append(video_info)

            next_page_token = response.get('nextPageToken')
            if not next_page_token:
                break

        return videos

    def get_watch_later_videos(self, max_results: int = 50) -> List[Dict]:
        """Get videos from Watch Later playlist"""
        try:
            playlist_id = self.get_watch_later_playlist_id()
            return self.get_playlist_videos(playlist_id, max_results)
        except Exception as e:
            print(f"Could not access Watch Later playlist: {e}")
            print("\nAvailable playlists:")
            playlists = self.get_user_playlists()
            for playlist in playlists[:10]:  # Show first 10
                print(f"  - {playlist['title']} (ID: {playlist['id']}) - {playlist['video_count']} videos")

            if len(playlists) > 10:
                print(f"  ... and {len(playlists) - 10} more playlists")

            print("\nYou can use a different playlist by modifying the code or creating a new playlist with some videos to test.")
            raise

    def create_playlist(self, title: str, description: str = "", privacy_status: str = "private") -> str:
        """Create a new playlist and return its ID"""
        request = self.youtube.playlists().insert(
            part="snippet,status",
            body={
                "snippet": {
                    "title": title,
                    "description": description,
                    "defaultLanguage": "en"
                },
                "status": {
                    "privacyStatus": privacy_status
                }
            }
        )
        response = request.execute()
        return response['id']

    def add_video_to_playlist(self, playlist_id: str, video_id: str) -> bool:
        """Add a video to a playlist"""
        try:
            request = self.youtube.playlistItems().insert(
                part="snippet",
                body={
                    "snippet": {
                        "playlistId": playlist_id,
                        "resourceId": {
                            "kind": "youtube#video",
                            "videoId": video_id
                        }
                    }
                }
            )
            request.execute()
            return True
        except Exception as e:
            print(f"Error adding video {video_id} to playlist: {e}")
            return False

    def remove_video_from_playlist(self, playlist_item_id: str) -> bool:
        """Remove a video from a playlist using playlist item ID"""
        try:
            request = self.youtube.playlistItems().delete(id=playlist_item_id)
            request.execute()
            return True
        except Exception as e:
            print(f"Error removing video {playlist_item_id} from playlist: {e}")
            return False

    def get_user_playlists(self) -> List[Dict]:
        """Get all playlists created by the authenticated user"""
        playlists = []
        next_page_token = None

        while True:
            request = self.youtube.playlists().list(
                part="snippet,contentDetails",
                mine=True,
                maxResults=50,
                pageToken=next_page_token
            )
            response = request.execute()

            for item in response['items']:
                playlist_info = {
                    'id': item['id'],
                    'title': item['snippet']['title'],
                    'description': item['snippet']['description'],
                    'video_count': item['contentDetails']['itemCount']
                }
                playlists.append(playlist_info)

            next_page_token = response.get('nextPageToken')
            if not next_page_token:
                break

        return playlists