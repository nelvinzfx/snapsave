# SnapSave

![Python](https://img.shields.io/badge/Python-3.7+-blue?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20Windows%20%7C%20macOS-lightgrey)
![Version](https://img.shields.io/badge/Version-1.0.0-orange)

A command-line Facebook video downloader that wraps the snapsave.app API. Supports 720p HD direct downloads and 1080p Full HD with server-side rendering.

## Screenshot

![SnapSave Screenshot](ss.png)

## Features

- Download Facebook videos in multiple qualities (SD, 720p HD, 1080p Full HD)
- Interactive quality selection
- Batch download from URL list file
- Progress bar for downloads and rendering
- Colored terminal output
- No authentication required

## Requirements

- Python 3.7+
- requests

## Installation

```bash
git clone https://github.com/nelvinzfx/snapsave.git
cd snapsave
pip install requests
```

## Usage

### Single Video Download

```bash
python snapsave.py "https://www.facebook.com/watch?v=123456789"
```

### Interactive Mode

```bash
python snapsave.py
```

### Batch Download

Create a text file with one URL per line:

```
https://www.facebook.com/watch?v=111111111
https://www.facebook.com/watch?v=222222222
https://www.facebook.com/watch?v=333333333
```

Then run:

```bash
python snapsave.py -b urls.txt -o ./downloads
```

### Options

| Option | Description |
|--------|-------------|
| `url` | Facebook video URL |
| `-b FILE` | Batch download from file |
| `-o DIR` | Output directory (default: current) |
| `-v` | Show version |
| `-h` | Show help |

## How It Works

1. Sends the Facebook URL to snapsave.app API endpoint
2. Receives an obfuscated JavaScript response
3. Decodes the response using a custom base conversion algorithm
4. Extracts available video qualities and download URLs
5. For 1080p: Initiates server-side rendering to merge video and audio streams
6. Downloads the video with progress tracking

### Quality Options

| Quality | Type | Description |
|---------|------|-------------|
| 1080p Full HD | Render | Requires ~30 seconds server-side rendering |
| 720p HD | Direct | Instant download, no processing required |
| SD | Direct | Lower quality fallback option |

## Output

Videos are saved with the format:

```
fb_{video_id}_{quality}.mp4
```
