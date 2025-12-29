# 🎬 YouTube Automation Manager

A powerful AI-powered YouTube automation tool with a user-friendly GUI that provides complete control over your YouTube channel. Built with LangChain AI agents, Azure OpenAI, and the YouTube Data API v3.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![YouTube API](https://img.shields.io/badge/YouTube-API%20v3-red.svg)

## 🌟 Features

### 📱 Comprehensive GUI Interface
A modern Tkinter-based interface organized into **7 intuitive tabs**:

1. **📤 Upload Video** - Manual video upload with full metadata control
2. **🎬 Manage Videos** - List, update, and delete your videos
3. **📺 Channel Info** - View channel statistics and details
4. **💬 Comments** - Get comments and reply to your audience
5. **📋 Playlists** - Create playlists and organize your content
6. **📊 Analytics** - View detailed video statistics
7. **🤖 Auto Upload** - AI-powered automatic video upload with metadata generation

### 🤖 AI-Powered Automation
- **Intelligent Metadata Generation**: AI automatically creates engaging titles, compelling descriptions, and relevant tags based on video filenames
- **Smart Video Selection**: Randomly selects videos from a specified folder
- **Natural Language Commands**: Use conversational language to manage your channel
- **Context-Aware Responses**: Maintains conversation history for better interactions

### 🎯 Complete YouTube Management
All 12 YouTube operations available:
- ✅ Upload videos with custom metadata
- ✅ List recent videos from your channel
- ✅ Update video metadata (title, description, tags, privacy)
- ✅ Delete videos
- ✅ Get channel information and statistics
- ✅ Retrieve video comments
- ✅ Reply to comments
- ✅ Create playlists
- ✅ Add videos to playlists
- ✅ Get video analytics and statistics
- ✅ Generate metadata from filenames
- ✅ Random video selection from folders

## 📋 Prerequisites

- Python 3.8 or higher
- Google Cloud Project with YouTube Data API v3 enabled
- Azure OpenAI account (for AI features)
- Active YouTube channel

## 🚀 Installation

### 1. Clone the Repository
```bash
git clone https://github.com/pritam-ray/Youtube-Automation.git
cd Youtube-Automation
```

### 2. Create Virtual Environment (Recommended)
```bash
python -m venv .venv

# On Windows
.venv\Scripts\activate

# On macOS/Linux
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Set Up YouTube API

#### Step 1: Create a Google Cloud Project
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click "Select a project" → "New Project"
3. Enter a project name and click "Create"

#### Step 2: Enable YouTube Data API v3
1. In your project dashboard, go to **"APIs & Services"** → **"Library"**
2. Search for **"YouTube Data API v3"**
3. Click on it and press **"Enable"**

#### Step 3: Create OAuth 2.0 Credentials
1. Go to **"APIs & Services"** → **"Credentials"**
2. Click **"Create Credentials"** → **"OAuth client ID"**
3. If prompted, configure the OAuth consent screen:
   - Choose **"External"** user type
   - Fill in:
     - App name (e.g., "YouTube Automation Manager")
     - User support email (your email)
     - Developer contact information (your email)
   - Click **"Save and Continue"**
   - On "Scopes" page, click **"Add or Remove Scopes"**
   - Add these scopes:
     - `https://www.googleapis.com/auth/youtube`
     - `https://www.googleapis.com/auth/youtube.upload`
     - `https://www.googleapis.com/auth/youtube.readonly`
     - `https://www.googleapis.com/auth/youtube.force-ssl`
   - Click **"Save and Continue"**
   - On "Test users" page, add your Google account email
   - Click **"Save and Continue"**
4. Go back to **"Credentials"** → **"Create Credentials"** → **"OAuth client ID"**
5. Choose **"Desktop app"** as Application type
6. Give it a name (e.g., "YouTube Desktop Client")
7. Click **"Create"**

#### Step 4: Download Credentials
1. Click the **download button (⬇)** next to your newly created OAuth client
2. Save the file as **`credentials.json`** in the project root directory

### 5. Set Up Azure OpenAI

Create a `.env` file in the project root with your Azure OpenAI credentials:

```env
AZURE_OPENAI_API_KEY=your_api_key_here
AZURE_OPENAI_ENDPOINT=your_endpoint_here
AZURE_OPENAI_DEPLOYMENT_NAME=your_deployment_name_here
AZURE_OPENAI_API_VERSION=2024-02-15-preview
```

**How to get Azure OpenAI credentials:**
1. Go to [Azure Portal](https://portal.azure.com/)
2. Create an Azure OpenAI resource
3. Go to "Keys and Endpoint" to get your API key and endpoint
4. Deploy a GPT model (e.g., gpt-4, gpt-35-turbo) and note the deployment name

## 💻 Usage

### Running the GUI Application

```bash
python youtube_manager_ui.py
```

On first run:
1. A browser window will open for YouTube authentication
2. Sign in with your Google account
3. Grant the requested permissions
4. Credentials will be saved in `token.pickle` for future use

### Running the CLI Script (Auto-Upload)

For automated uploads without GUI:

```bash
python random_youtube_upload.py
```

This script will:
1. Pick a random video from your configured folder
2. Generate AI-powered metadata (title, description, tags)
3. Upload to YouTube with the specified privacy setting

## 📖 Detailed Feature Guide

### 📤 Manual Upload
1. Open the **"Upload Video"** tab
2. Browse and select your video file
3. Enter title, description, and tags
4. Choose privacy setting (Private/Unlisted/Public)
5. Click **"Upload Video"**

### 🤖 AI Auto-Upload
1. Open the **"Auto Upload"** tab
2. Browse to select a folder containing videos
3. Choose privacy setting
4. Click **"Start Auto Upload"**
5. AI will:
   - Select a random video
   - Generate engaging metadata
   - Upload to YouTube automatically

### 🎬 Video Management
**List Videos:**
- Enter number of videos to list
- Click "List Videos" to see recent uploads

**Update Video:**
- Enter Video ID
- Fill in fields you want to update (leave others blank)
- Click "Update Video"

**Delete Video:**
- Enter Video ID
- Click "Delete Video"
- Confirm deletion

### 💬 Comment Management
**Get Comments:**
- Enter Video ID
- Specify max number of comments
- Click "Get Comments"

**Reply to Comment:**
- Enter Comment ID (from the comments list)
- Type your reply
- Click "Post Reply"

### 📋 Playlist Management
**Create Playlist:**
- Enter playlist title and description
- Choose privacy setting
- Click "Create Playlist"

**Add Video to Playlist:**
- Enter Playlist ID
- Enter Video ID
- Click "Add to Playlist"

### 📊 Analytics
- Enter Video ID
- Click "Get Analytics"
- View views, likes, comments count, and publish date

## 🗂️ Project Structure

```
Youtube-Automation/
│
├── youtube_manager_ui.py      # Main GUI application
├── random_youtube_upload.py   # CLI auto-upload script
├── requirements.txt            # Python dependencies
├── credentials.json            # YouTube API credentials (you create this)
├── .env                        # Azure OpenAI config (you create this)
├── token.pickle               # Saved auth token (auto-generated)
├── youtube_response.txt       # Last operation response (auto-generated)
└── README.md                  # This file
```

## 🔧 Configuration

### Folder Path for Auto-Upload
Default folder: `C:\Users\ADMIN\Downloads\automated_vids\standup_vids`

To change:
1. Open GUI → "Auto Upload" tab
2. Click "Browse" to select a different folder
3. Or edit the default path in `youtube_manager_ui.py` line 103

### Supported Video Formats
- `.mp4` (recommended)
- `.avi`
- `.mov`
- `.mkv`
- `.flv`
- `.wmv`
- `.webm`

### Video Category
Default: Category 22 (People & Blogs)

To change, edit the `categoryId` in the upload functions:
- `youtube_manager_ui.py` line 155
- `random_youtube_upload.py` line 173

**Common categories:**
- 1: Film & Animation
- 10: Music
- 17: Sports
- 20: Gaming
- 22: People & Blogs
- 23: Comedy
- 24: Entertainment
- 26: Howto & Style
- 27: Education
- 28: Science & Technology

## 🛠️ Troubleshooting

### "credentials.json not found"
- Ensure you've downloaded OAuth credentials from Google Cloud Console
- Place the file in the project root directory
- File must be named exactly `credentials.json`

### "ModuleNotFoundError"
```bash
# Reinstall dependencies
pip install -r requirements.txt
```

### "Azure OpenAI Authentication Error"
- Check your `.env` file exists and has correct values
- Verify your Azure OpenAI deployment is active
- Ensure API key hasn't expired

### "Google Auth Error"
- Delete `token.pickle` and re-authenticate
- Check if your app is still in "Testing" mode in Google Cloud Console
- Verify your email is added as a test user

### "Quota Exceeded"
YouTube API has daily quota limits:
- Free tier: 10,000 units/day
- Upload: 1,600 units per video
- Update: 50 units
- List: 1 unit

**Solution:** Wait 24 hours or request quota increase in Google Cloud Console

### GUI Not Opening
```bash
# Use virtual environment Python explicitly
.venv\Scripts\python.exe youtube_manager_ui.py
```

## 🔐 Security Best Practices

1. **Never commit sensitive files:**
   - `credentials.json`
   - `.env`
   - `token.pickle`

2. **Add to `.gitignore`:**
```gitignore
credentials.json
.env
token.pickle
*.pyc
__pycache__/
.venv/
```

3. **Rotate API keys regularly**
4. **Use environment variables for production**
5. **Keep dependencies updated:** `pip install --upgrade -r requirements.txt`

## 📊 API Quota Management

YouTube API uses a quota system. Here are the costs:

| Operation | Quota Cost |
|-----------|------------|
| Upload video | 1,600 |
| Update video | 50 |
| Delete video | 50 |
| List videos | 1 |
| Get comments | 1 |
| Reply to comment | 50 |
| Create playlist | 50 |
| Add to playlist | 50 |
| Get channel info | 1 |
| Get video analytics | 1 |

**Daily limit:** 10,000 units (free tier)

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see below for details:

```
MIT License

Copyright (c) 2025

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 🙏 Acknowledgments

- [Google YouTube Data API v3](https://developers.google.com/youtube/v3)
- [LangChain](https://github.com/langchain-ai/langchain)
- [Azure OpenAI](https://azure.microsoft.com/en-us/products/ai-services/openai-service)
- [Python Tkinter](https://docs.python.org/3/library/tkinter.html)

## 📧 Contact

Pritam Ray - [@pritam-ray](https://github.com/pritam-ray)

Project Link: [https://github.com/pritam-ray/Youtube-Automation](https://github.com/pritam-ray/Youtube-Automation)

---

⭐ If you find this project useful, please consider giving it a star on GitHub!
