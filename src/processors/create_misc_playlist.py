#!/usr/bin/env python3
"""
Create a Misc playlist for unclassified videos
"""

import json
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from youtube_client import YouTubeClient

def load_environment():
    """Load environment variables from .env file if it exists"""
    import os
    env_file = '.env'
    if os.path.exists(env_file):
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key] = value

def create_misc_playlist():
    """Create misc playlist and add unclassified videos"""

    # Load environment
    load_environment()

    # Initialize YouTube client
    print("Initializing YouTube client...")
    youtube_client = YouTubeClient()

    # Load unclassified videos
    print("Loading unclassified videos...")
    with open('unclassified_videos.json', 'r') as f:
        unclassified_videos = json.load(f)

    print(f"Found {len(unclassified_videos)} unclassified videos")

    # Create the misc playlist
    print("Creating 'Auto-Sorted: Misc' playlist...")
    try:
        playlist_id = youtube_client.create_playlist(
            title="Auto-Sorted: Misc",
            description="Videos that didn't fit into specific categories - art, politics, niche topics, and edge cases"
        )
        print(f"Created playlist with ID: {playlist_id}")

        # Add videos to the playlist
        success_count = 0
        failed_videos = []

        print(f"Adding {len(unclassified_videos)} videos to playlist...")

        for i, video in enumerate(unclassified_videos, 1):
            video_id = video.get('video_id')
            title = video.get('title', 'Unknown title')

            if video_id:
                print(f"  {i:2d}/{len(unclassified_videos)}: Adding '{title[:50]}{'...' if len(title) > 50 else ''}'")

                if youtube_client.add_video_to_playlist(playlist_id, video_id):
                    success_count += 1
                else:
                    failed_videos.append(video)
                    print(f"    ❌ Failed to add video: {title}")

            # Small delay to be nice to the API
            if i % 10 == 0:
                print(f"  Progress: {i}/{len(unclassified_videos)} videos processed")
                import time
                time.sleep(1)

        print(f"\n✅ Successfully added {success_count}/{len(unclassified_videos)} videos to 'Auto-Sorted: Misc'")

        if failed_videos:
            print(f"❌ {len(failed_videos)} videos failed to add:")
            for video in failed_videos:
                print(f"  - {video.get('title', 'Unknown')}")

        # Update the batch processor's progress to include misc playlist
        try:
            with open('batch_output/progress.json', 'r') as f:
                progress = json.load(f)

            progress['playlists_created']['Misc'] = playlist_id

            with open('batch_output/progress.json', 'w') as f:
                json.dump(progress, f, indent=2)

            print("Updated batch processor progress file")
        except Exception as e:
            print(f"Warning: Could not update progress file: {e}")

        return playlist_id, success_count

    except Exception as e:
        print(f"Error creating misc playlist: {e}")
        return None, 0

def main():
    """Main function"""
    print("=" * 60)
    print("Creating Misc Playlist for Unclassified Videos")
    print("=" * 60)

    try:
        playlist_id, success_count = create_misc_playlist()

        if playlist_id:
            print(f"\n🎉 Success! Created 'Auto-Sorted: Misc' playlist with {success_count} videos")
            print(f"Playlist ID: {playlist_id}")
            print("\nYou now have organized:")
            print("- Finance, Psychology, Health, etc. (main categories)")
            print("- Misc (art, politics, niche content, edge cases)")
        else:
            print("\n❌ Failed to create misc playlist")

    except Exception as e:
        print(f"\nError: {e}")

if __name__ == "__main__":
    main()