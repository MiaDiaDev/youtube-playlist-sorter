#!/usr/bin/env python3
"""
Batch processor for large Watch Later playlists with resume functionality
"""

import json
import time
import os
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

from youtube_client import YouTubeClient
from claude_classifier import VideoClassifier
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

class BatchProcessor:
    def __init__(self, csv_file: str, categories: List[str], output_dir: str = "batch_output"):
        self.csv_file = csv_file
        self.categories = categories
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        # Progress tracking files
        self.progress_file = self.output_dir / "progress.json"
        self.classifications_file = self.output_dir / "classifications.json"
        self.videos_file = self.output_dir / "videos_metadata.json"

        # Initialize clients
        self.youtube_client = YouTubeClient()
        self.classifier = VideoClassifier()
        self.csv_processor = CSVProcessor(self.youtube_client, csv_file)

    def load_progress(self) -> Dict:
        """Load existing progress or create new"""
        if self.progress_file.exists():
            with open(self.progress_file, 'r') as f:
                return json.load(f)

        return {
            "videos_processed": 0,
            "classification_complete": False,
            "playlists_created": {},
            "last_updated": None,
            "batch_size": 50,
            "current_batch": 0
        }

    def save_progress(self, progress: Dict):
        """Save progress to file"""
        progress["last_updated"] = datetime.now().isoformat()
        with open(self.progress_file, 'w') as f:
            json.dump(progress, f, indent=2)

    def load_or_fetch_videos(self, max_videos: Optional[int] = None) -> List[Dict]:
        """Load videos from cache or fetch from API"""
        if self.videos_file.exists():
            print("Loading videos from cache...")
            with open(self.videos_file, 'r') as f:
                videos = json.load(f)
                if max_videos:
                    videos = videos[:max_videos]
                print(f"Loaded {len(videos)} videos from cache")
                return videos

        print("Fetching videos from YouTube API...")
        videos = self.csv_processor.process_csv_to_videos(max_videos=max_videos)

        # Cache the results
        with open(self.videos_file, 'w') as f:
            json.dump(videos, f, indent=2, ensure_ascii=False)

        return videos

    def classify_videos_in_batches(self, videos: List[Dict], batch_size: int = 10) -> Dict[str, List[Dict]]:
        """Classify videos in batches with progress tracking"""

        # Load existing classifications if available
        all_classifications = {category: [] for category in self.categories}
        if self.classifications_file.exists():
            with open(self.classifications_file, 'r') as f:
                existing = json.load(f)
                for category in self.categories:
                    if category in existing:
                        all_classifications[category] = existing[category]

        progress = self.load_progress()
        start_index = progress["videos_processed"]

        print(f"Starting classification from video {start_index + 1}")

        # Process remaining videos in batches
        for i in range(start_index, len(videos), batch_size):
            batch = videos[i:i + batch_size]
            batch_num = (i // batch_size) + 1
            total_batches = (len(videos) + batch_size - 1) // batch_size

            print(f"\nProcessing batch {batch_num}/{total_batches} (videos {i+1}-{min(i+batch_size, len(videos))})")

            try:
                # Classify this batch
                batch_classifications = self.classifier.classify_videos(batch, self.categories)

                # Merge with existing classifications
                for category, category_videos in batch_classifications.items():
                    all_classifications[category].extend(category_videos)

                # Update progress
                progress["videos_processed"] = min(i + batch_size, len(videos))
                progress["current_batch"] = batch_num
                self.save_progress(progress)

                # Save classifications
                with open(self.classifications_file, 'w') as f:
                    json.dump(all_classifications, f, indent=2, ensure_ascii=False)

                print(f"Batch {batch_num} completed. Total processed: {progress['videos_processed']}/{len(videos)}")

                # Small delay to be nice to APIs
                time.sleep(2)

            except Exception as e:
                print(f"Error processing batch {batch_num}: {e}")
                print("Progress saved. You can resume by running the script again.")
                raise

        progress["classification_complete"] = True
        self.save_progress(progress)

        return all_classifications

    def create_playlists_from_classifications(self, classifications: Dict[str, List[Dict]], dry_run: bool = False) -> Dict[str, str]:
        """Create playlists with progress tracking"""
        progress = self.load_progress()
        playlist_ids = progress.get("playlists_created", {})

        for category, videos in classifications.items():
            if not videos:
                print(f"Skipping '{category}' - no videos assigned")
                continue

            if category in playlist_ids:
                print(f"Playlist for '{category}' already exists: {playlist_ids[category]}")
                continue

            playlist_title = f"Auto-Sorted: {category}"

            if dry_run:
                print(f"[DRY RUN] Would create playlist: '{playlist_title}' with {len(videos)} videos")
                playlist_ids[category] = "dry-run-id"
                continue

            print(f"Creating playlist: '{playlist_title}' with {len(videos)} videos...")

            try:
                # Create the playlist
                playlist_id = self.youtube_client.create_playlist(
                    title=playlist_title,
                    description=f"Automatically sorted {category} videos from Watch Later playlist"
                )
                playlist_ids[category] = playlist_id

                # Add videos to the playlist (in batches to handle quota)
                success_count = 0
                for i, video in enumerate(videos):
                    video_id = video.get('video_id')
                    if video_id:
                        if self.youtube_client.add_video_to_playlist(playlist_id, video_id):
                            success_count += 1

                        # Small delay every 10 videos
                        if (i + 1) % 10 == 0:
                            time.sleep(1)

                print(f"Successfully added {success_count}/{len(videos)} videos to '{playlist_title}'")

                # Save progress after each playlist
                progress["playlists_created"] = playlist_ids
                self.save_progress(progress)

            except Exception as e:
                print(f"Error creating playlist '{playlist_title}': {e}")
                continue

        return playlist_ids

    def process_full_playlist(self, max_videos: Optional[int] = None, batch_size: int = 10, dry_run: bool = False):
        """Process the entire playlist with resume capability"""
        print("=== Batch Processing Watch Later Playlist ===")
        print(f"Target videos: {max_videos or 'ALL'}")
        print(f"Batch size: {batch_size}")
        print(f"Mode: {'DRY RUN' if dry_run else 'LIVE'}")
        print(f"Categories: {', '.join(self.categories)}")
        print()

        try:
            # Step 1: Load/fetch video metadata
            videos = self.load_or_fetch_videos(max_videos)

            # Step 2: Classify videos in batches
            classifications = self.classify_videos_in_batches(videos, batch_size)

            # Step 3: Show results
            print("\n=== Classification Results ===")
            total_classified = 0
            for category, category_videos in classifications.items():
                count = len(category_videos)
                total_classified += count
                print(f"{category}: {count} videos")

            print(f"\nTotal classified: {total_classified}/{len(videos)} videos")

            # Step 4: Create playlists
            if not dry_run:
                print("\n=== Creating Playlists ===")
                playlist_ids = self.create_playlists_from_classifications(classifications, dry_run=False)
                print(f"\nCompleted! Created {len([p for p in playlist_ids.values() if p != 'dry-run-id'])} playlists.")
            else:
                print("\n=== Dry Run Summary ===")
                self.create_playlists_from_classifications(classifications, dry_run=True)
                print("\nDry run completed! No playlists were created.")

        except KeyboardInterrupt:
            print("\nProcess interrupted by user. Progress has been saved.")
            print("Run the script again to resume from where you left off.")
        except Exception as e:
            print(f"\nError: {e}")
            print("Progress has been saved. You can resume by running the script again.")


def main():
    """CLI for batch processing"""
    import argparse

    # Load environment variables
    load_environment()

    parser = argparse.ArgumentParser(description="Batch process large Watch Later playlist")
    parser.add_argument('--csv-file', default='watch_later_videos.csv', help='CSV file with video IDs')
    parser.add_argument('--max-videos', type=int, help='Maximum videos to process')
    parser.add_argument('--batch-size', type=int, default=10, help='Videos per batch for classification')
    parser.add_argument('--categories', default='Finance,Psychology,Health,Cooking,Technology,Travel,Music,Productivity,Relationships,Fitness')
    parser.add_argument('--dry-run', action='store_true', help='Preview without creating playlists')
    parser.add_argument('--resume', action='store_true', help='Resume from saved progress')

    args = parser.parse_args()

    categories = [cat.strip() for cat in args.categories.split(',')]

    processor = BatchProcessor(args.csv_file, categories)
    processor.process_full_playlist(
        max_videos=args.max_videos,
        batch_size=args.batch_size,
        dry_run=args.dry_run
    )

if __name__ == "__main__":
    main()