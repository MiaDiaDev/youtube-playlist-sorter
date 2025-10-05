#!/usr/bin/env python3
"""
Analyze video content to suggest appropriate categories
"""

from youtube_client import YouTubeClient
from csv_processor import CSVProcessor
import json

def analyze_videos(csv_file: str, max_videos: int = 50):
    """Analyze videos and extract titles/descriptions for category analysis"""

    # Initialize YouTube client
    youtube_client = YouTubeClient()

    # Process CSV
    csv_processor = CSVProcessor(youtube_client, csv_file)
    videos = csv_processor.process_csv_to_videos(max_videos=max_videos)

    print(f"Analyzing {len(videos)} videos from Watch Later playlist:\n")

    for i, video in enumerate(videos, 1):
        title = video['title']
        channel = video['channel_title']
        description = video['description'][:200] + "..." if len(video['description']) > 200 else video['description']

        print(f"{i:2d}. {title}")
        print(f"    Channel: {channel}")
        print(f"    Description: {description}")
        print()

    # Save to file for Claude analysis
    analysis_data = []
    for video in videos:
        analysis_data.append({
            'title': video['title'],
            'channel': video['channel_title'],
            'description': video['description'][:500]  # Limit description
        })

    with open('video_analysis.json', 'w', encoding='utf-8') as f:
        json.dump(analysis_data, f, indent=2, ensure_ascii=False)

    print(f"Saved detailed analysis to video_analysis.json")

if __name__ == "__main__":
    analyze_videos("watch_later_videos.csv", max_videos=40)