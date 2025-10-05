#!/usr/bin/env python3
"""
Process Google Takeout data to extract Watch Later videos
"""

import json
import re
from typing import List, Dict, Optional
from pathlib import Path

class TakeoutProcessor:
    def __init__(self, takeout_path: str):
        """Initialize with path to extracted Google Takeout folder"""
        self.takeout_path = Path(takeout_path)
        self.youtube_path = self.takeout_path / "YouTube and YouTube Music"

    def find_watch_later_file(self) -> Optional[Path]:
        """Find the Watch Later playlist file in takeout data"""
        possible_paths = [
            self.youtube_path / "playlists" / "Watch later.json",
            self.youtube_path / "playlists" / "watch-later.json",
            self.youtube_path / "my-playlists" / "Watch later.json",
            self.youtube_path / "my-playlists" / "watch-later.json",
        ]

        for path in possible_paths:
            if path.exists():
                return path

        # Search for any file containing "watch" and "later"
        if self.youtube_path.exists():
            for file in self.youtube_path.rglob("*.json"):
                if "watch" in file.name.lower() and "later" in file.name.lower():
                    return file

        return None

    def extract_video_id_from_url(self, url: str) -> Optional[str]:
        """Extract video ID from YouTube URL"""
        patterns = [
            r'(?:youtube\.com/watch\?v=|youtu\.be/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com/embed/([a-zA-Z0-9_-]{11})',
        ]

        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)

        return None

    def process_watch_later_json(self) -> List[Dict]:
        """Process the Watch Later JSON file and extract video data"""
        watch_later_file = self.find_watch_later_file()

        if not watch_later_file:
            raise FileNotFoundError(
                "Could not find Watch Later playlist in takeout data. "
                "Make sure you've extracted the Google Takeout archive and "
                "included YouTube data."
            )

        print(f"Found Watch Later file: {watch_later_file}")

        with open(watch_later_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        videos = []

        # Handle different possible JSON structures
        if isinstance(data, dict):
            if 'videos' in data:
                video_list = data['videos']
            elif 'items' in data:
                video_list = data['items']
            else:
                video_list = [data]
        elif isinstance(data, list):
            video_list = data
        else:
            raise ValueError("Unexpected JSON structure in Watch Later file")

        for item in video_list:
            # Extract video information
            video_info = {}

            # Try different field names that might contain the title
            title_fields = ['title', 'snippet', 'titleText', 'name']
            for field in title_fields:
                if field in item:
                    if isinstance(item[field], str):
                        video_info['title'] = item[field]
                        break
                    elif isinstance(item[field], dict) and 'title' in item[field]:
                        video_info['title'] = item[field]['title']
                        break

            # Try different field names for URL/ID
            url_fields = ['contentUrl', 'url', 'videoId', 'id']
            for field in url_fields:
                if field in item:
                    if field == 'videoId' or field == 'id':
                        video_info['video_id'] = item[field]
                    else:
                        video_id = self.extract_video_id_from_url(item[field])
                        if video_id:
                            video_info['video_id'] = video_id
                    break

            # Try to get description
            desc_fields = ['description', 'snippet', 'descriptionText']
            for field in desc_fields:
                if field in item:
                    if isinstance(item[field], str):
                        video_info['description'] = item[field][:500]  # Limit length
                        break
                    elif isinstance(item[field], dict) and 'description' in item[field]:
                        video_info['description'] = item[field]['description'][:500]
                        break

            # Set defaults for missing fields
            video_info.setdefault('title', 'Unknown Title')
            video_info.setdefault('description', 'No description available')
            video_info.setdefault('channel_title', 'Unknown Channel')

            if 'video_id' in video_info:
                videos.append(video_info)

        print(f"Extracted {len(videos)} videos from Watch Later")
        return videos

def main():
    """CLI for testing the takeout processor"""
    import argparse

    parser = argparse.ArgumentParser(description="Process Google Takeout Watch Later data")
    parser.add_argument('takeout_path', help='Path to extracted Google Takeout folder')
    parser.add_argument('--output', help='Output JSON file (optional)')

    args = parser.parse_args()

    try:
        processor = TakeoutProcessor(args.takeout_path)
        videos = processor.process_watch_later_json()

        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(videos, f, indent=2, ensure_ascii=False)
            print(f"Saved {len(videos)} videos to {args.output}")
        else:
            print("\nSample videos:")
            for i, video in enumerate(videos[:5]):
                print(f"{i+1}. {video['title']}")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()