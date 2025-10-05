# YouTube Playlist Sorter

A Python application that uses YouTube Data API v3 and Anthropic Claude to automatically cluster videos from your Watch Later playlist into topic-based playlists.

## Setup

1. **Activate virtual environment:**
   ```bash
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up YouTube Data API v3:**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select existing one
   - Enable YouTube Data API v3
   - Create OAuth 2.0 credentials (Desktop application type)
   - Download the credentials file and save as `client_secrets.json` in project root

4. **Set up Anthropic Claude API:**
   - Get API key from [Anthropic Console](https://console.anthropic.com/)
   - Set environment variable: `export ANTHROPIC_API_KEY="your-api-key-here"`

5. **Copy environment template:**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

## Usage

### Option 1: Use Google Takeout (for Watch Later access)
1. Go to [Google Takeout](https://takeout.google.com/)
2. Select "YouTube and YouTube Music"
3. Download and extract the archive
4. Run with takeout data:
```bash
python main.py --takeout-path "/path/to/extracted/takeout" --dry-run
```

### Option 2: Use existing playlist
```bash
python main.py --playlist-id "YOUR_PLAYLIST_ID" --dry-run
```

### Option 3: Try Watch Later (may not work due to API restrictions)
```bash
python main.py --dry-run
```

Options:
- `--dry-run`: Preview categorization without creating playlists
- `--categories`: Comma-separated list of custom categories (default: "Finance,Health,Technology,Entertainment,Education,Lifestyle")
- `--takeout-path`: Path to Google Takeout folder containing YouTube data
- `--playlist-id`: Use specific playlist ID instead of Watch Later

## Files

- `main.py`: Main application script
- `youtube_client.py`: YouTube API wrapper
- `claude_classifier.py`: Claude-based video classification
- `takeout_processor.py`: Google Takeout data processor
- `client_secrets.json`: YouTube OAuth credentials (you need to create this)
- `.env`: Environment variables (you need to create this)

## Development Commands

```bash
# Activate virtual environment
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the application
python main.py

# Run with custom categories
python main.py --categories "Finance,Health,Technology,Cooking,Travel"

# Dry run to preview without creating playlists
python main.py --dry-run

# Deactivate virtual environment when done
deactivate
```