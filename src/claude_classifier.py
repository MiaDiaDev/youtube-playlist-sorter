import os
from typing import List, Dict, Optional
from anthropic import Anthropic

class VideoClassifier:
    def __init__(self, api_key: Optional[str] = None):
        """Initialize Claude classifier with API key"""
        self.api_key = api_key or os.getenv('ANTHROPIC_API_KEY')
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is required")

        self.client = Anthropic(api_key=self.api_key)
        self.model = "claude-3-5-sonnet-20241022"

    def classify_videos(self, videos: List[Dict], categories: List[str]) -> Dict[str, List[Dict]]:
        """
        Classify videos into categories using Claude

        Args:
            videos: List of video dictionaries with title, description, etc.
            categories: List of category names

        Returns:
            Dictionary mapping category names to lists of videos
        """
        if not videos:
            return {category: [] for category in categories}

        # Process videos in batches to avoid token limits
        batch_size = 10
        all_classifications = {}

        for i in range(0, len(videos), batch_size):
            batch = videos[i:i + batch_size]
            batch_classifications = self._classify_batch(batch, categories)

            # Merge batch results
            for category, video_list in batch_classifications.items():
                if category not in all_classifications:
                    all_classifications[category] = []
                all_classifications[category].extend(video_list)

        # Ensure all categories are present in result
        for category in categories:
            if category not in all_classifications:
                all_classifications[category] = []

        return all_classifications

    def _classify_batch(self, videos: List[Dict], categories: List[str]) -> Dict[str, List[Dict]]:
        """Classify a batch of videos"""

        # Prepare video information for Claude
        video_texts = []
        for i, video in enumerate(videos):
            title = video.get('title', 'No title')
            description = video.get('description', 'No description')[:500]  # Limit description length
            channel = video.get('channel_title', 'Unknown channel')

            video_text = f"Video {i+1}:\nTitle: {title}\nChannel: {channel}\nDescription: {description}\n"
            video_texts.append(video_text)

        videos_text = "\n".join(video_texts)
        categories_text = ", ".join(categories)

        prompt = f"""You are helping to categorize YouTube videos into topical playlists.

Here are the available categories: {categories_text}

Please analyze each video and assign it to the most appropriate category based on its title, channel, and description. Consider the main topic or theme that the video covers.

Videos to categorize:
{videos_text}

Please respond with a JSON object where each key is a category name and the value is a list of video numbers (1, 2, 3, etc.) that belong to that category. Each video should be assigned to exactly one category - choose the best fit.

If a video doesn't clearly fit any category, assign it to the most relevant one or suggest "Other" if none of the provided categories are appropriate.

Example format:
{{
    "Finance": [1, 3],
    "Health": [2],
    "Technology": [4, 5]
}}"""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2000,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )

            # Parse Claude's response
            response_text = response.content[0].text.strip()

            # Extract JSON from response (in case there's extra text)
            import json
            import re

            # Find JSON in the response
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                classifications = json.loads(json_str)
            else:
                raise ValueError("No valid JSON found in Claude's response")

            # Convert video numbers back to video objects
            result = {}
            for category in categories:
                result[category] = []
                if category in classifications:
                    for video_num in classifications[category]:
                        if 1 <= video_num <= len(videos):
                            video_with_category = videos[video_num - 1].copy()
                            video_with_category['assigned_category'] = category
                            result[category].append(video_with_category)

            return result

        except Exception as e:
            print(f"Error classifying videos: {e}")
            # Fallback: assign all videos to first category
            fallback_result = {category: [] for category in categories}
            if categories:
                for video in videos:
                    video_with_category = video.copy()
                    video_with_category['assigned_category'] = categories[0]
                    fallback_result[categories[0]].append(video_with_category)

            return fallback_result

    def get_category_summary(self, videos: List[Dict]) -> str:
        """Get a summary of what types of content are in a category"""
        if not videos:
            return "No videos in this category"

        video_titles = [v.get('title', 'No title') for v in videos[:5]]  # First 5 titles
        titles_text = "\n".join(f"- {title}" for title in video_titles)

        prompt = f"""Here are some YouTube video titles from a category:

{titles_text}

Please provide a brief 1-2 sentence summary of what type of content this category contains."""

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=200,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )

            return response.content[0].text.strip()

        except Exception as e:
            print(f"Error generating summary: {e}")
            return f"Category contains {len(videos)} videos"