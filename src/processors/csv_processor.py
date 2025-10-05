#!/usr/bin/env python3
"""
Process CSV file containing YouTube video IDs to get full video metadata
"""

import csv
import re
from typing import List, Dict, Optional
from pathlib import Path

class CSVProcessor:
    def __init__(self, youtube_client, csv_path: str = "watch_later_videos.csv"):
        """Initialize with YouTube client and CSV path"""
        self.youtube_client = youtube_client
        self.csv_path = Path(csv_path)

    def extract_video_id_from_url(self, url_or_id: str) -> Optional[str]:
        """Extract video ID from YouTube URL or return if already an ID"""
        # If it's already a video ID (11 characters, alphanumeric + _ -)
        if re.match(r'^[a-zA-Z0-9_-]{11}$', url_or_id):
            return url_or_id

        # Extract from URL
        patterns = [
            r'(?:youtube\.com/watch\?v=|youtu\.be/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com/embed/([a-zA-Z0-9_-]{11})',
        ]

        for pattern in patterns:
            match = re.search(pattern, url_or_id)
            if match:
                return match.group(1)

        return None

    def read_csv_video_ids(self) -> List[str]:
        """Read video IDs from CSV file"""
        if not self.csv_path.exists():
            raise FileNotFoundError(f"CSV file not found: {self.csv_path}")

        video_ids = []

        with open(self.csv_path, 'r', encoding='utf-8') as f:
            # Try to detect if it has headers
            sample = f.read(1024)
            f.seek(0)

            # Check if first line looks like headers (contains non-video-ID text)
            first_line = f.readline().strip()
            f.seek(0)

            has_headers = not re.match(r'^[a-zA-Z0-9_-]{11}', first_line.split(',')[0])

            reader = csv.reader(f)

            if has_headers:
                next(reader)  # Skip header row

            for row in reader:
                if row:  # Skip empty rows
                    video_id = self.extract_video_id_from_url(row[0].strip())
                    if video_id:
                        video_ids.append(video_id)

        print(f"Found {len(video_ids)} video IDs in CSV")
        return video_ids

    def get_video_metadata_batch(self, video_ids: List[str]) -> List[Dict]:
        """Get metadata for multiple videos using YouTube API"""
        videos = []
        batch_size = 50  # YouTube API allows up to 50 video IDs per request

        for i in range(0, len(video_ids), batch_size):
            batch_ids = video_ids[i:i + batch_size]

            try:
                request = self.youtube_client.youtube.videos().list(
                    part="snippet,contentDetails",
                    id=",".join(batch_ids)
                )
                response = request.execute()

                for item in response.get('items', []):
                    video_info = {
                        'video_id': item['id'],
                        'title': item['snippet']['title'],
                        'description': item['snippet']['description'][:500],  # Limit description
                        'channel_title': item['snippet']['channelTitle'],
                        'published_at': item['snippet']['publishedAt'],
                        'duration': item['contentDetails']['duration'],
                        'tags': item['snippet'].get('tags', [])
                    }
                    videos.append(video_info)

            except Exception as e:
                print(f"Error fetching metadata for batch {i//batch_size + 1}: {e}")
                continue

        print(f"Successfully retrieved metadata for {len(videos)}/{len(video_ids)} videos")
        return videos

    def process_csv_to_videos(self, max_videos: Optional[int] = None) -> List[Dict]:
        """Process CSV file and return list of video metadata"""
        video_ids = self.read_csv_video_ids()

        if max_videos:
            video_ids = video_ids[:max_videos]
            print(f"Limited to first {max_videos} videos")

        videos = self.get_video_metadata_batch(video_ids)
        return videos


def main():
    """CLI for testing the CSV processor"""
    import argparse
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from youtube_client import YouTubeClient

    parser = argparse.ArgumentParser(description="Process CSV file with YouTube video IDs")
    parser.add_argument('csv_path', help='Path to CSV file with video IDs')
    parser.add_argument('--max-videos', type=int, help='Maximum number of videos to process')
    parser.add_argument('--output', help='Output JSON file (optional)')

    args = parser.parse_args()

    try:
        # Initialize YouTube client
        youtube_client = YouTubeClient()

        # Process CSV
        processor = CSVProcessor(youtube_client, args.csv_path)
        videos = processor.process_csv_to_videos(max_videos=args.max_videos)

        if args.output:
            import json
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(videos, f, indent=2, ensure_ascii=False)
            print(f"Saved {len(videos)} videos to {args.output}")
        else:
            print("\nSample videos:")
            for i, video in enumerate(videos[:5]):
                print(f"{i+1}. {video['title']} - {video['channel_title']}")

    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()