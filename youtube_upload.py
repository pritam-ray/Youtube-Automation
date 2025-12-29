import os
from pathlib import Path
from langchain.agents import create_agent
from langchain_openai import AzureChatOpenAI
from dataclasses import dataclass
from langchain.tools import tool, ToolRuntime
from langgraph.checkpoint.memory import InMemorySaver
from langchain.agents.structured_output import ToolStrategy
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
import pickle
import random


# Load .env file
with open(Path(__file__).parent / ".env", 'r') as f:
    for line in f:
        if line.strip() and not line.startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            key, value = key.strip(), value.strip()
            os.environ[key] = value
            if key == "AZURE_OPENAI_API_VERSION":
                os.environ["OPENAI_API_VERSION"] = value


SYSTEM_PROMPT = """You are an expert YouTube video metadata generator and channel manager.

Your job is to:
1. Analyze the video filename
2. Generate an engaging title
3. Write a compelling description
4. Create relevant tags
5. Upload the video as public

Additional capabilities:
- Update video metadata (title, description, tags, privacy)
- Delete videos
- Get and reply to comments
- Create playlists and add videos to them
- Get video analytics and statistics
- Manage channel content

Be creative and make the metadata appealing to viewers based on the genre of the video."""


# YouTube API scopes - Using all available scopes
SCOPES = [
    'https://www.googleapis.com/auth/youtube',
    'https://www.googleapis.com/auth/youtube.upload',
    'https://www.googleapis.com/auth/youtube.readonly',
    'https://www.googleapis.com/auth/youtube.force-ssl',
    'https://www.googleapis.com/auth/youtubepartner',
    'https://www.googleapis.com/auth/youtube.download'
]


def get_youtube_service():
    """Get authenticated YouTube service."""
    creds = None
    token_path = Path(__file__).parent / 'token.pickle'
    credentials_path = Path(__file__).parent / 'credentials.json'
    
    # Load saved credentials
    if token_path.exists():
        with open(token_path, 'rb') as token:
            creds = pickle.load(token)
    
    # If no valid credentials, authenticate
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not credentials_path.exists():
                return None, "credentials.json not found. Please download it from Google Cloud Console."
            flow = InstalledAppFlow.from_client_secrets_file(
                str(credentials_path), SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save credentials
        with open(token_path, 'wb') as token:
            pickle.dump(creds, token)
    
    youtube = build('youtube', 'v3', credentials=creds)
    return youtube, None


@dataclass
class Context:
    """Custom runtime context schema."""
    user_id: str


@tool
def get_random_video_from_folder(runtime: ToolRuntime[Context]) -> str:
    """Get a random video from the standup videos folder."""
    try:
        folder_path = Path(r"C:\Users\ADMIN\Downloads\automated_vids\standup_vids")
        
        if not folder_path.exists():
            return f"Error: Folder not found at {folder_path}"
        
        # Video file extensions
        video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm'}
        
        # Get all video files
        video_files = [f for f in folder_path.iterdir() 
                      if f.is_file() and f.suffix.lower() in video_extensions]
        
        if not video_files:
            return "Error: No video files found in the folder"
        
        # Pick a random video
        selected_video = random.choice(video_files)
        
        return f"Selected video: {selected_video.name}|{selected_video}"
    
    except Exception as e:
        return f"Error selecting video: {str(e)}"


@tool
def generate_metadata(runtime: ToolRuntime[Context], filename: str) -> str:
    """Generate title, description, and tags based on the video filename."""
    # Remove file extension
    name_without_ext = Path(filename).stem
    
    # Clean up the name (replace underscores, hyphens with spaces)
    clean_name = name_without_ext.replace('_', ' ').replace('-', ' ')
    
    return f"Filename for metadata generation: {clean_name}"


@tool
def upload_video(runtime: ToolRuntime[Context], video_path: str, title: str, 
                 description: str = "", tags: str = "", privacy: str = "private") -> str:
    """Upload a video to YouTube.
    
    Args:
        video_path: Path to the video file
        title: Video title
        description: Video description (optional)
        tags: Comma-separated tags (optional)
        privacy: Privacy status - private, unlisted, or public (default: private)
    """
    try:
        youtube, error = get_youtube_service()
        if error:
            return f"Error: {error}"
        
        video_file = Path(video_path)
        if not video_file.exists():
            return f"Error: Video file not found at {video_path}"
        
        # Prepare video metadata
        body = {
            'snippet': {
                'title': title,
                'description': description,
                'tags': [tag.strip() for tag in tags.split(',') if tag.strip()],
                'categoryId': '22'  # People & Blogs category
            },
            'status': {
                'privacyStatus': privacy,
                'selfDeclaredMadeForKids': False
            }
        }
        
        # Upload video
        media = MediaFileUpload(str(video_file), chunksize=-1, resumable=True)
        request = youtube.videos().insert(
            part='snippet,status',
            body=body,
            media_body=media
        )
        
        response = request.execute()
        video_id = response['id']
        video_url = f"https://www.youtube.com/watch?v={video_id}"
        
        return f"Video uploaded successfully! Video ID: {video_id}, URL: {video_url}, Title: {title}, Privacy: {privacy}"
    
    except Exception as e:
        return f"Error uploading video: {str(e)}"


@tool
def get_channel_info(runtime: ToolRuntime[Context]) -> str:
    """Get information about the authenticated YouTube channel."""
    try:
        youtube, error = get_youtube_service()
        if error:
            return f"Error: {error}"
        
        request = youtube.channels().list(
            part='snippet,statistics',
            mine=True
        )
        response = request.execute()
        
        if not response['items']:
            return "No channel found for this account."
        
        channel = response['items'][0]
        snippet = channel['snippet']
        stats = channel['statistics']
        
        info = f"Channel: {snippet['title']}\n"
        info += f"Subscribers: {stats.get('subscriberCount', 'Hidden')}\n"
        info += f"Total Videos: {stats.get('videoCount', '0')}\n"
        info += f"Total Views: {stats.get('viewCount', '0')}"
        
        return info
    
    except Exception as e:
        return f"Error getting channel info: {str(e)}"


@tool
def list_recent_videos(runtime: ToolRuntime[Context], max_results: int = 5) -> str:
    """List recent videos from the channel.
    
    Args:
        max_results: Number of videos to retrieve (default: 5, max: 50)
    """
    try:
        youtube, error = get_youtube_service()
        if error:
            return f"Error: {error}"
        
        # Get channel ID
        channel_request = youtube.channels().list(
            part='id',
            mine=True
        )
        channel_response = channel_request.execute()
        
        if not channel_response['items']:
            return "No channel found."
        
        channel_id = channel_response['items'][0]['id']
        
        # Get recent videos
        search_request = youtube.search().list(
            part='snippet',
            channelId=channel_id,
            maxResults=min(max_results, 50),
            order='date',
            type='video'
        )
        search_response = search_request.execute()
        
        if not search_response['items']:
            return "No videos found on this channel."
        
        videos_info = "Recent Videos:\n\n"
        for idx, item in enumerate(search_response['items'], 1):
            title = item['snippet']['title']
            video_id = item['id']['videoId']
            published = item['snippet']['publishedAt'][:10]
            videos_info += f"{idx}. {title}\n   ID: {video_id}\n   Published: {published}\n\n"
        
        return videos_info
    
    except Exception as e:
        return f"Error listing videos: {str(e)}"


@tool
def update_video_metadata(runtime: ToolRuntime[Context], video_id: str, 
                          title: str = None, description: str = None, 
                          tags: str = None, privacy: str = None) -> str:
    """Update metadata of an existing video.
    
    Args:
        video_id: YouTube video ID
        title: New title (optional)
        description: New description (optional)
        tags: New comma-separated tags (optional)
        privacy: New privacy status - private, unlisted, or public (optional)
    """
    try:
        youtube, error = get_youtube_service()
        if error:
            return f"Error: {error}"
        
        # Get current video details
        video_response = youtube.videos().list(
            part='snippet,status',
            id=video_id
        ).execute()
        
        if not video_response['items']:
            return f"Video with ID {video_id} not found"
        
        video = video_response['items'][0]
        
        # Update fields if provided
        if title:
            video['snippet']['title'] = title
        if description:
            video['snippet']['description'] = description
        if tags:
            video['snippet']['tags'] = [tag.strip() for tag in tags.split(',') if tag.strip()]
        if privacy:
            video['status']['privacyStatus'] = privacy
        
        # Update video
        update_response = youtube.videos().update(
            part='snippet,status',
            body=video
        ).execute()
        
        return f"Video updated successfully! Video ID: {video_id}, Title: {update_response['snippet']['title']}"
    
    except Exception as e:
        return f"Error updating video: {str(e)}"


@tool
def delete_video(runtime: ToolRuntime[Context], video_id: str) -> str:
    """Delete a video from YouTube.
    
    Args:
        video_id: YouTube video ID to delete
    """
    try:
        youtube, error = get_youtube_service()
        if error:
            return f"Error: {error}"
        
        youtube.videos().delete(id=video_id).execute()
        return f"Video {video_id} deleted successfully!"
    
    except Exception as e:
        return f"Error deleting video: {str(e)}"


@tool
def get_video_comments(runtime: ToolRuntime[Context], video_id: str, max_results: int = 10) -> str:
    """Get comments from a video.
    
    Args:
        video_id: YouTube video ID
        max_results: Number of comments to retrieve (default: 10)
    """
    try:
        youtube, error = get_youtube_service()
        if error:
            return f"Error: {error}"
        
        response = youtube.commentThreads().list(
            part='snippet',
            videoId=video_id,
            maxResults=max_results,
            order='relevance'
        ).execute()
        
        if not response.get('items'):
            return f"No comments found for video {video_id}"
        
        comments_info = f"Comments on video {video_id}:\n\n"
        for idx, item in enumerate(response['items'], 1):
            comment = item['snippet']['topLevelComment']['snippet']
            author = comment['authorDisplayName']
            text = comment['textDisplay']
            likes = comment['likeCount']
            comments_info += f"{idx}. {author} ({likes} likes):\n   {text}\n\n"
        
        return comments_info
    
    except Exception as e:
        return f"Error getting comments: {str(e)}"


@tool
def reply_to_comment(runtime: ToolRuntime[Context], comment_id: str, reply_text: str) -> str:
    """Reply to a comment on a video.
    
    Args:
        comment_id: YouTube comment ID
        reply_text: The reply text
    """
    try:
        youtube, error = get_youtube_service()
        if error:
            return f"Error: {error}"
        
        response = youtube.comments().insert(
            part='snippet',
            body={
                'snippet': {
                    'parentId': comment_id,
                    'textOriginal': reply_text
                }
            }
        ).execute()
        
        return f"Reply posted successfully! Comment ID: {response['id']}"
    
    except Exception as e:
        return f"Error replying to comment: {str(e)}"


@tool
def create_playlist(runtime: ToolRuntime[Context], title: str, description: str = "", privacy: str = "private") -> str:
    """Create a new playlist.
    
    Args:
        title: Playlist title
        description: Playlist description (optional)
        privacy: Privacy status - private, unlisted, or public (default: private)
    """
    try:
        youtube, error = get_youtube_service()
        if error:
            return f"Error: {error}"
        
        response = youtube.playlists().insert(
            part='snippet,status',
            body={
                'snippet': {
                    'title': title,
                    'description': description
                },
                'status': {
                    'privacyStatus': privacy
                }
            }
        ).execute()
        
        playlist_id = response['id']
        return f"Playlist created successfully! Playlist ID: {playlist_id}, Title: {title}"
    
    except Exception as e:
        return f"Error creating playlist: {str(e)}"


@tool
def add_video_to_playlist(runtime: ToolRuntime[Context], playlist_id: str, video_id: str) -> str:
    """Add a video to a playlist.
    
    Args:
        playlist_id: YouTube playlist ID
        video_id: YouTube video ID to add
    """
    try:
        youtube, error = get_youtube_service()
        if error:
            return f"Error: {error}"
        
        response = youtube.playlistItems().insert(
            part='snippet',
            body={
                'snippet': {
                    'playlistId': playlist_id,
                    'resourceId': {
                        'kind': 'youtube#video',
                        'videoId': video_id
                    }
                }
            }
        ).execute()
        
        return f"Video {video_id} added to playlist {playlist_id} successfully!"
    
    except Exception as e:
        return f"Error adding video to playlist: {str(e)}"


@tool
def get_video_analytics(runtime: ToolRuntime[Context], video_id: str) -> str:
    """Get statistics and analytics for a video.
    
    Args:
        video_id: YouTube video ID
    """
    try:
        youtube, error = get_youtube_service()
        if error:
            return f"Error: {error}"
        
        response = youtube.videos().list(
            part='statistics,snippet',
            id=video_id
        ).execute()
        
        if not response['items']:
            return f"Video {video_id} not found"
        
        video = response['items'][0]
        stats = video['statistics']
        snippet = video['snippet']
        
        info = f"Video Analytics for: {snippet['title']}\n\n"
        info += f"Views: {stats.get('viewCount', '0')}\n"
        info += f"Likes: {stats.get('likeCount', '0')}\n"
        info += f"Comments: {stats.get('commentCount', '0')}\n"
        info += f"Published: {snippet['publishedAt'][:10]}\n"
        
        return info
    
    except Exception as e:
        return f"Error getting video analytics: {str(e)}"


# Create Azure OpenAI model
llm = AzureChatOpenAI(
    azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"), 
    temperature=0.7,
    max_tokens=500,
    timeout=30
)


@dataclass
class ResponseFormat:
    """Response schema for the agent."""
    # A helpful response (always required)
    response: str
    # Action taken or status
    action_summary: str | None = None


checkpointer = InMemorySaver()

agent = create_agent(
    model=llm,
    system_prompt=SYSTEM_PROMPT,
    tools=[
        get_random_video_from_folder, 
        generate_metadata, 
        upload_video, 
        get_channel_info, 
        list_recent_videos,
        update_video_metadata,
        delete_video,
        get_video_comments,
        reply_to_comment,
        create_playlist,
        add_video_to_playlist,
        get_video_analytics
    ],
    context_schema=Context,
    response_format=ToolStrategy(ResponseFormat),
    checkpointer=checkpointer
)


# `thread_id` is a unique identifier for a given conversation.
config = {"configurable": {"thread_id": "youtube_auto_upload"}}

print("YouTube Auto-Upload Agent - Ready!")
print("=" * 60)
print("This script will:")
print("  1. Pick a random video from C:\\Users\\ADMIN\\Downloads\\standup_vids")
print("  2. Generate title, description, and tags based on filename")
print("  3. Upload it to YouTube as PUBLIC")
print("=" * 60)

# Automatic upload process
question = """Please do the following:
1. Get a random video from the folder
2. Based on the video filename, generate:
   - An engaging, catchy title for a stand-up comedy video
   - A compelling description (2-3 sentences) that will attract viewers
   - Relevant tags (comedy, standup, funny, etc.)
3. Upload the video to YouTube as PUBLIC with the generated metadata

Make sure the title is engaging and the description encourages viewers to watch!"""

print("\n🎬 Starting automatic upload process...")

# Run the agent 
response = agent.invoke(
    {"messages": [{"role": "user", "content": question}]},
    config=config,
    context=Context(user_id="1")
)

# Parse and write the structured response
structured = response['structured_response']
output = f"Response: {structured.response}\n"
if structured.action_summary:
    output += f"\nAction Summary: {structured.action_summary}\n"

print("\n" + "=" * 60)
print(output)
print("=" * 60)

# Write to file
with open('youtube_response.txt', 'w', encoding='utf-8') as file:
    file.write(output)
print("\nResponse saved to youtube_response.txt")
