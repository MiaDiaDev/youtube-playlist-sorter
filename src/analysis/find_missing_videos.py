#!/usr/bin/env python3
"""
Find videos that couldn't be processed (failed to fetch from YouTube API)
"""

import csv
import json
import re

def extract_video_id_from_url(url_or_id: str):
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

def find_missing_videos():
    """Find videos from CSV that couldn't be fetched"""

    # Read all video IDs from CSV
    print("Reading video IDs from CSV...")
    csv_video_ids = []

    with open('watch_later_videos.csv', 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        next(reader)  # Skip header

        for row in reader:
            if row:  # Skip empty rows
                video_id = extract_video_id_from_url(row[0].strip())
                if video_id:
                    csv_video_ids.append(video_id)

    print(f"Found {len(csv_video_ids)} video IDs in CSV")

    # Read successfully fetched videos
    print("Reading successfully fetched videos...")
    with open('batch_output/videos_metadata.json', 'r') as f:
        fetched_videos = json.load(f)

    fetched_video_ids = {video['video_id'] for video in fetched_videos}
    print(f"Successfully fetched {len(fetched_video_ids)} videos")

    # Find missing videos
    missing_video_ids = []
    for video_id in csv_video_ids:
        if video_id not in fetched_video_ids:
            missing_video_ids.append(video_id)

    print(f"\n{len(missing_video_ids)} videos couldn't be fetched:")
    print("=" * 80)

    if missing_video_ids:
        for i, video_id in enumerate(missing_video_ids, 1):
            youtube_url = f"https://www.youtube.com/watch?v={video_id}"
            print(f"{i:2d}. {video_id} - {youtube_url}")

        # Save to file
        missing_data = [{"video_id": vid, "youtube_url": f"https://www.youtube.com/watch?v={vid}"}
                       for vid in missing_video_ids]

        with open('missing_videos.json', 'w') as f:
            json.dump(missing_data, f, indent=2)

        print(f"\nSaved missing video IDs to 'missing_videos.json'")

        # Analysis
        print(f"\n" + "="*80)
        print("ANALYSIS:")
        print("="*80)
        print(f"Videos in CSV: {len(csv_video_ids)}")
        print(f"Successfully fetched: {len(fetched_video_ids)}")
        print(f"Couldn't fetch: {len(missing_video_ids)}")
        print(f"Success rate: {len(fetched_video_ids)/len(csv_video_ids)*100:.1f}%")

        print(f"\nReasons videos couldn't be fetched:")
        print("- Video was deleted by creator")
        print("- Video was made private")
        print("- Video is region-blocked")
        print("- Invalid video ID")
        print("- YouTube channel terminated")
    else:
        print("All videos were successfully fetched!")

    return missing_video_ids

if __name__ == "__main__":
    find_missing_videos()