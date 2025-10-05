# YouTube Playlist Sorter

[![Python 3.7+](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![YouTube Data API v3](https://img.shields.io/badge/YouTube%20Data%20API-v3-red.svg)](https://developers.google.com/youtube/v3)
[![Claude AI](https://img.shields.io/badge/AI-Anthropic%20Claude-purple.svg)](https://www.anthropic.com/)

Automatically organize your YouTube Watch Later playlist using AI-powered video classification. This tool uses Anthropic's Claude AI to intelligently categorize videos into topic-based playlists, transforming your chaotic Watch Later queue into a well-organized content library.

## 🎯 What It Does

- **Analyzes** your YouTube Watch Later playlist (or any playlist)
- **Classifies** videos using Claude AI into meaningful categories
- **Creates** organized playlists automatically (Finance, Health, Technology, etc.)
- **Handles** edge cases with a miscellaneous playlist
- **Supports** batch processing with resume functionality
- **Works** with Google Takeout data when Watch Later API access is restricted

## 📊 Example Results

After processing 564 videos, you'll get organized playlists like:
- **Auto-Sorted: Finance** (106 videos)
- **Auto-Sorted: Productivity** (89 videos)
- **Auto-Sorted: Psychology** (77 videos)
- **Auto-Sorted: Technology** (73 videos)
- **Auto-Sorted: Health** (71 videos)
- **Auto-Sorted: Misc** (52 videos - art, politics, niche content)

## 🚀 Quick Start

### Prerequisites

1. **YouTube Data API v3 credentials**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Enable YouTube Data API v3
   - Create OAuth 2.0 credentials (Desktop application)
   - Download as `client_secrets.json`

2. **Anthropic Claude API key**
   - Get from [Anthropic Console](https://console.anthropic.com/)

### Installation

```bash
# Clone the repository
git clone https://github.com/MiaDiaDev/youtube-playlist-sorter.git
cd youtube-playlist-sorter

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your ANTHROPIC_API_KEY
# Place client_secrets.json in project root
```

### Usage

#### Option 1: Use with Google Takeout (Recommended for Watch Later)

```bash
# Export your YouTube data from Google Takeout
# Extract and find your watch_later_videos.csv

# Process with CSV file
python src/batch_processor.py --csv-file watch_later_videos.csv --dry-run

# Actually create playlists
python src/batch_processor.py --csv-file watch_later_videos.csv
```

#### Option 2: Use with Existing Playlist

```bash
# Find your playlist ID from YouTube URL
python src/main.py --playlist-id "YOUR_PLAYLIST_ID" --dry-run

# Create organized playlists
python src/main.py --playlist-id "YOUR_PLAYLIST_ID"
```

#### Option 3: Try Watch Later Direct Access

```bash
# May not work due to API restrictions
python src/main.py --dry-run
```

## 📁 Project Structure

```
youtube-playlist-sorter/
├── src/
│   ├── main.py                 # Main application
│   ├── batch_processor.py      # Large-scale processing with resume
│   ├── youtube_client.py       # YouTube API wrapper
│   ├── claude_classifier.py    # AI video classification
│   ├── processors/
│   │   ├── csv_processor.py    # Google Takeout CSV handling
│   │   ├── takeout_processor.py # JSON takeout processing
│   │   └── create_misc_playlist.py # Handle unclassified videos
│   └── analysis/
│       ├── analyze_content.py  # Content analysis tools
│       ├── find_missing_videos.py # Identify failed videos
│       └── analyze_unclassified.py # Edge case analysis
├── requirements.txt            # Python dependencies
├── .env.example               # Environment template
└── README.md                  # This file
```

## ⚙️ Configuration

### Categories

Default categories: `Finance`, `Psychology`, `Health`, `Cooking`, `Technology`, `Travel`, `Music`, `Productivity`, `Relationships`, `Fitness`

Customize with:
```bash
python src/batch_processor.py --categories "Finance,Health,Technology,Music,Education"
```

### Command Line Options

```bash
--csv-file PATH           # Use Google Takeout CSV file
--playlist-id ID          # Use specific YouTube playlist
--categories LIST         # Comma-separated category list
--max-videos N           # Limit number of videos to process
--batch-size N           # Videos per AI classification batch
--dry-run                # Preview without creating playlists
```

## 🛠️ Advanced Usage

### Resume Interrupted Processing

The batch processor automatically saves progress and can resume:

```bash
# If interrupted, simply run the same command again
python src/batch_processor.py --csv-file watch_later_videos.csv
```

### Handle Unclassified Videos

Create a misc playlist for videos that don't fit standard categories:

```bash
python src/processors/create_misc_playlist.py
```

### Analyze Your Content

```bash
# Analyze video content patterns
python src/analysis/analyze_content.py

# Find videos that couldn't be processed
python src/analysis/find_missing_videos.py

# See what videos weren't classified
python src/analysis/analyze_unclassified.py
```

## 📋 API Limits & Costs

### YouTube Data API v3
- **Free tier**: 10,000 quota units/day
- **Cost per video**: ~50 units to add to playlist
- **Recommendation**: Process in batches over multiple days for large playlists

### Anthropic Claude API
- **Cost**: ~$0.003 per 1K input tokens
- **Typical usage**: ~$1 for 500 videos
- **Efficiency**: Processes 10 videos per API call

## 🔧 Troubleshooting

### Common Issues

1. **"Quota exceeded"**: Wait for YouTube API quota reset (midnight PT)
2. **"Watch Later not accessible"**: Use Google Takeout CSV method
3. **"Client secrets not found"**: Ensure `client_secrets.json` is in project root
4. **Classification failures**: Some videos are too niche/unclear for categorization

### Getting Google Takeout Data

1. Go to [Google Takeout](https://takeout.google.com/)
2. Select "YouTube and YouTube Music"
3. Download and extract
4. Find `watch_later_videos.csv` in the extracted data

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Anthropic Claude](https://www.anthropic.com/) for intelligent video classification
- [YouTube Data API v3](https://developers.google.com/youtube/v3) for playlist management
- [Google Takeout](https://takeout.google.com/) for data export capabilities

## ⚠️ Disclaimer

This tool is for personal use. Ensure you comply with YouTube's Terms of Service and API usage policies. The tool processes your own data and creates playlists in your account with your explicit permission.