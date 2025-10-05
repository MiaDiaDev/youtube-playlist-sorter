#!/usr/bin/env python3
"""
Analyze which videos couldn't be classified
"""

import json

def find_unclassified_videos():
    """Find videos that were fetched but not classified"""

    # Load all fetched videos
    with open('batch_output/videos_metadata.json', 'r') as f:
        all_videos = json.load(f)

    # Load classifications
    with open('batch_output/classifications.json', 'r') as f:
        classifications = json.load(f)

    # Get all classified video IDs
    classified_video_ids = set()
    for category, videos in classifications.items():
        for video in videos:
            classified_video_ids.add(video['video_id'])

    # Find unclassified videos
    unclassified_videos = []
    for video in all_videos:
        if video['video_id'] not in classified_video_ids:
            unclassified_videos.append(video)

    print(f"Total videos fetched: {len(all_videos)}")
    print(f"Total videos classified: {len(classified_video_ids)}")
    print(f"Unclassified videos: {len(unclassified_videos)}")
    print("\n" + "="*80)
    print("UNCLASSIFIED VIDEOS:")
    print("="*80)

    for i, video in enumerate(unclassified_videos, 1):
        title = video.get('title', 'No title')
        channel = video.get('channel_title', 'Unknown channel')
        description = video.get('description', 'No description')

        # Truncate long descriptions
        if len(description) > 150:
            description = description[:150] + "..."

        print(f"\n{i:2d}. {title}")
        print(f"    Channel: {channel}")
        print(f"    Description: {description}")
        print(f"    Video ID: {video['video_id']}")

    # Save to file
    with open('unclassified_videos.json', 'w') as f:
        json.dump(unclassified_videos, f, indent=2, ensure_ascii=False)

    print(f"\n\nSaved {len(unclassified_videos)} unclassified videos to 'unclassified_videos.json'")

    # Analyze patterns
    print(f"\n" + "="*80)
    print("ANALYSIS:")
    print("="*80)

    # Check for common patterns
    short_titles = [v for v in unclassified_videos if len(v.get('title', '')) < 20]
    non_english = [v for v in unclassified_videos if any(char > '\u007F' for char in v.get('title', ''))]
    short_descriptions = [v for v in unclassified_videos if len(v.get('description', '')) < 50]

    print(f"Videos with short titles (<20 chars): {len(short_titles)}")
    print(f"Videos with non-ASCII characters: {len(non_english)}")
    print(f"Videos with short descriptions (<50 chars): {len(short_descriptions)}")

    return unclassified_videos

if __name__ == "__main__":
    find_unclassified_videos()