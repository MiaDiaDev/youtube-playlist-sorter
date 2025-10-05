#!/usr/bin/env python3
"""
YouTube Playlist Sorter
Automatically categorize videos from your Watch Later playlist into topic-based playlists.
"""

import argparse
import os
import sys
from typing import List, Dict

from youtube_client import YouTubeClient
from claude_classifier import VideoClassifier
from processors.takeout_processor import TakeoutProcessor
from processors.csv_processor import CSVProcessor


def load_environment():
    """Load environment variables from .env file if it exists"""
    env_file = '.env'
    if os.path.exists(env_file):
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key] = value


def print_video_summary(videos: List[Dict], title: str):
    """Print a summary of videos"""
    print(f"\n{title}:")
    print(f"Total videos: {len(videos)}")

    if videos:
        print("Sample videos:")
        for i, video in enumerate(videos[:3]):
            print(f"  {i+1}. {video.get('title', 'No title')} ({video.get('channel_title', 'Unknown channel')})")

        if len(videos) > 3:
            print(f"  ... and {len(videos) - 3} more")


def create_playlists_from_categories(youtube_client: YouTubeClient,
                                   classifications: Dict[str, List[Dict]],
                                   dry_run: bool = False) -> Dict[str, str]:
    """Create playlists for each category and add videos"""
    playlist_ids = {}

    for category, videos in classifications.items():
        if not videos:
            print(f"\nSkipping '{category}' - no videos assigned")
            continue

        playlist_title = f"Auto-Sorted: {category}"

        if dry_run:
            print(f"\n[DRY RUN] Would create playlist: '{playlist_title}' with {len(videos)} videos")
            print_video_summary(videos, f"Videos for {category}")
            playlist_ids[category] = "dry-run-id"
            continue

        print(f"\nCreating playlist: '{playlist_title}'")

        try:
            # Create the playlist
            playlist_id = youtube_client.create_playlist(
                title=playlist_title,
                description=f"Automatically sorted {category} videos from Watch Later playlist"
            )
            playlist_ids[category] = playlist_id

            # Add videos to the playlist
            success_count = 0
            for video in videos:
                video_id = video.get('video_id')
                if video_id:
                    if youtube_client.add_video_to_playlist(playlist_id, video_id):
                        success_count += 1
                    else:
                        print(f"  Failed to add: {video.get('title', 'Unknown title')}")

            print(f"  Successfully added {success_count}/{len(videos)} videos to '{playlist_title}'")

        except Exception as e:
            print(f"  Error creating playlist '{playlist_title}': {e}")

    return playlist_ids


def main():
    parser = argparse.ArgumentParser(description="Sort YouTube Watch Later playlist into topic-based playlists")
    parser.add_argument('--dry-run', action='store_true',
                       help='Preview categorization without creating playlists')
    parser.add_argument('--categories', type=str,
                       default='Finance,Health,Technology,Entertainment,Education,Lifestyle',
                       help='Comma-separated list of categories (default: Finance,Health,Technology,Entertainment,Education,Lifestyle)')
    parser.add_argument('--max-videos', type=int, default=50,
                       help='Maximum number of videos to process from Watch Later (default: 50)')
    parser.add_argument('--remove-from-watch-later', action='store_true',
                       help='Remove videos from Watch Later after sorting (use with caution)')
    parser.add_argument('--playlist-id', type=str,
                       help='Use specific playlist ID instead of Watch Later')
    parser.add_argument('--takeout-path', type=str,
                       help='Path to Google Takeout folder containing YouTube data')
    parser.add_argument('--csv-file', type=str,
                       help='Path to CSV file containing video IDs (e.g., from Google Takeout)')

    args = parser.parse_args()

    # Load environment variables
    load_environment()

    # Parse categories
    categories = [cat.strip() for cat in args.categories.split(',') if cat.strip()]

    print("YouTube Playlist Sorter")
    print("=" * 50)
    print(f"Categories: {', '.join(categories)}")
    print(f"Max videos to process: {args.max_videos}")
    print(f"Mode: {'DRY RUN' if args.dry_run else 'LIVE'}")
    print()

    try:
        # Initialize clients
        print("Initializing YouTube client...")
        youtube_client = YouTubeClient()

        print("Initializing Claude classifier...")
        classifier = VideoClassifier()

        # Get videos from different sources
        if args.csv_file:
            print(f"Processing CSV file: {args.csv_file}...")
            csv_processor = CSVProcessor(youtube_client, args.csv_file)
            videos = csv_processor.process_csv_to_videos(max_videos=args.max_videos)
        elif args.takeout_path:
            print(f"Processing Google Takeout data from {args.takeout_path}...")
            processor = TakeoutProcessor(args.takeout_path)
            all_videos = processor.process_watch_later_json()
            videos = all_videos[:args.max_videos]  # Limit to max_videos
            print(f"Loaded {len(videos)} videos from Google Takeout (limited to {args.max_videos})")
        elif args.playlist_id:
            print(f"Fetching videos from playlist {args.playlist_id} (max {args.max_videos})...")
            videos = youtube_client.get_playlist_videos(args.playlist_id, max_results=args.max_videos)
        else:
            print(f"Fetching Watch Later videos (max {args.max_videos})...")
            videos = youtube_client.get_watch_later_videos(max_results=args.max_videos)

        if not videos:
            playlist_name = f"playlist {args.playlist_id}" if args.playlist_id else "Watch Later playlist"
            print(f"No videos found in {playlist_name}!")
            return

        playlist_name = f"playlist {args.playlist_id}" if args.playlist_id else "Watch Later"
        print(f"Found {len(videos)} videos in {playlist_name}")

        # Classify videos
        print("\nAnalyzing videos with Claude...")
        classifications = classifier.classify_videos(videos, categories)

        # Show classification results
        print("\nClassification Results:")
        print("=" * 50)

        total_classified = 0
        for category, category_videos in classifications.items():
            print(f"\n{category}: {len(category_videos)} videos")
            total_classified += len(category_videos)

            if category_videos and not args.dry_run:
                # Show a sample of videos in this category
                for i, video in enumerate(category_videos[:2]):
                    print(f"  - {video.get('title', 'No title')}")
                if len(category_videos) > 2:
                    print(f"  ... and {len(category_videos) - 2} more")

        print(f"\nTotal classified: {total_classified}/{len(videos)} videos")

        # Create playlists
        if not args.dry_run:
            print("\nCreating playlists...")
            playlist_ids = create_playlists_from_categories(youtube_client, classifications, dry_run=False)

            # Optionally remove from Watch Later
            if args.remove_from_watch_later and playlist_ids:
                print("\nRemoving sorted videos from Watch Later...")
                removed_count = 0
                for category_videos in classifications.values():
                    for video in category_videos:
                        playlist_item_id = video.get('playlist_item_id')
                        if playlist_item_id:
                            if youtube_client.remove_video_from_playlist(playlist_item_id):
                                removed_count += 1

                print(f"Removed {removed_count} videos from Watch Later")

            print(f"\nCompleted! Created {len([p for p in playlist_ids.values() if p != 'dry-run-id'])} playlists.")

        else:
            # Dry run mode
            create_playlists_from_categories(youtube_client, classifications, dry_run=True)
            print("\nDry run completed! No playlists were created.")
            print("Run without --dry-run to actually create the playlists.")

    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\nError: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()