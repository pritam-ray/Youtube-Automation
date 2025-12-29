import os
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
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
import threading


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


# YouTube API scopes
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
    
    if token_path.exists():
        with open(token_path, 'rb') as token:
            creds = pickle.load(token)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not credentials_path.exists():
                return None, "credentials.json not found. Please download it from Google Cloud Console."
            flow = InstalledAppFlow.from_client_secrets_file(
                str(credentials_path), SCOPES)
            creds = flow.run_local_server(port=0)
        
        with open(token_path, 'wb') as token:
            pickle.dump(creds, token)
    
    youtube = build('youtube', 'v3', credentials=creds)
    return youtube, None


@dataclass
class Context:
    """Custom runtime context schema."""
    user_id: str


@tool
def get_random_video_from_folder(runtime: ToolRuntime[Context], folder_path: str = None) -> str:
    """Get a random video from the specified folder."""
    try:
        if not folder_path:
            folder_path = r"C:\Users\ADMIN\Downloads\automated_vids\standup_vids"
        
        folder = Path(folder_path)
        
        if not folder.exists():
            return f"Error: Folder not found at {folder_path}"
        
        video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm'}
        video_files = [f for f in folder.iterdir() 
                      if f.is_file() and f.suffix.lower() in video_extensions]
        
        if not video_files:
            return "Error: No video files found in the folder"
        
        selected_video = random.choice(video_files)
        return f"Selected video: {selected_video.name}|{selected_video}"
    
    except Exception as e:
        return f"Error selecting video: {str(e)}"


@tool
def generate_metadata(runtime: ToolRuntime[Context], filename: str) -> str:
    """Generate title, description, and tags based on the video filename."""
    name_without_ext = Path(filename).stem
    clean_name = name_without_ext.replace('_', ' ').replace('-', ' ')
    return f"Filename for metadata generation: {clean_name}"


@tool
def upload_video(runtime: ToolRuntime[Context], video_path: str, title: str, 
                 description: str = "", tags: str = "", privacy: str = "private") -> str:
    """Upload a video to YouTube."""
    try:
        youtube, error = get_youtube_service()
        if error:
            return f"Error: {error}"
        
        video_file = Path(video_path)
        if not video_file.exists():
            return f"Error: Video file not found at {video_path}"
        
        body = {
            'snippet': {
                'title': title,
                'description': description,
                'tags': [tag.strip() for tag in tags.split(',') if tag.strip()],
                'categoryId': '22'
            },
            'status': {
                'privacyStatus': privacy,
                'selfDeclaredMadeForKids': False
            }
        }
        
        media = MediaFileUpload(str(video_file), chunksize=-1, resumable=True)
        request = youtube.videos().insert(
            part='snippet,status',
            body=body,
            media_body=media
        )
        
        response = request.execute()
        video_id = response['id']
        video_url = f"https://www.youtube.com/watch?v={video_id}"
        
        return f"Video uploaded successfully!\nVideo ID: {video_id}\nURL: {video_url}\nTitle: {title}\nPrivacy: {privacy}"
    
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
    """List recent videos from the channel."""
    try:
        youtube, error = get_youtube_service()
        if error:
            return f"Error: {error}"
        
        channel_request = youtube.channels().list(part='id', mine=True)
        channel_response = channel_request.execute()
        
        if not channel_response['items']:
            return "No channel found."
        
        channel_id = channel_response['items'][0]['id']
        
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
    """Update metadata of an existing video."""
    try:
        youtube, error = get_youtube_service()
        if error:
            return f"Error: {error}"
        
        video_response = youtube.videos().list(
            part='snippet,status',
            id=video_id
        ).execute()
        
        if not video_response['items']:
            return f"Video with ID {video_id} not found"
        
        video = video_response['items'][0]
        
        if title:
            video['snippet']['title'] = title
        if description:
            video['snippet']['description'] = description
        if tags:
            video['snippet']['tags'] = [tag.strip() for tag in tags.split(',') if tag.strip()]
        if privacy:
            video['status']['privacyStatus'] = privacy
        
        update_response = youtube.videos().update(
            part='snippet,status',
            body=video
        ).execute()
        
        return f"Video updated successfully!\nVideo ID: {video_id}\nTitle: {update_response['snippet']['title']}"
    
    except Exception as e:
        return f"Error updating video: {str(e)}"


@tool
def delete_video(runtime: ToolRuntime[Context], video_id: str) -> str:
    """Delete a video from YouTube."""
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
    """Get comments from a video."""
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
            comment_id = item['snippet']['topLevelComment']['id']
            author = comment['authorDisplayName']
            text = comment['textDisplay']
            likes = comment['likeCount']
            comments_info += f"{idx}. {author} ({likes} likes) [ID: {comment_id}]:\n   {text}\n\n"
        
        return comments_info
    
    except Exception as e:
        return f"Error getting comments: {str(e)}"


@tool
def reply_to_comment(runtime: ToolRuntime[Context], comment_id: str, reply_text: str) -> str:
    """Reply to a comment on a video."""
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
    """Create a new playlist."""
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
        return f"Playlist created successfully!\nPlaylist ID: {playlist_id}\nTitle: {title}"
    
    except Exception as e:
        return f"Error creating playlist: {str(e)}"


@tool
def add_video_to_playlist(runtime: ToolRuntime[Context], playlist_id: str, video_id: str) -> str:
    """Add a video to a playlist."""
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
    """Get statistics and analytics for a video."""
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


@dataclass
class ResponseFormat:
    """Response schema for the agent."""
    response: str
    action_summary: str | None = None


# Create AI agent
llm = AzureChatOpenAI(
    azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"), 
    temperature=0.7,
    max_tokens=500,
    timeout=30
)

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


class YouTubeManagerUI:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Manager - All Features")
        self.root.geometry("1000x700")
        
        # Thread ID for agent
        self.config = {"configurable": {"thread_id": "youtube_ui_session"}}
        self.context = Context(user_id="1")
        
        # Create main notebook (tabs)
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Create tabs
        self.create_upload_tab()
        self.create_video_management_tab()
        self.create_channel_tab()
        self.create_comments_tab()
        self.create_playlist_tab()
        self.create_analytics_tab()
        self.create_auto_upload_tab()
        
    def create_upload_tab(self):
        """Tab for manual video upload"""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="📤 Upload Video")
        
        # Video path
        ttk.Label(tab, text="Video File:", font=('Arial', 10, 'bold')).grid(row=0, column=0, sticky='w', padx=10, pady=5)
        self.upload_video_path = tk.StringVar()
        ttk.Entry(tab, textvariable=self.upload_video_path, width=50).grid(row=0, column=1, padx=10, pady=5)
        ttk.Button(tab, text="Browse", command=self.browse_video).grid(row=0, column=2, padx=5, pady=5)
        
        # Title
        ttk.Label(tab, text="Title:", font=('Arial', 10, 'bold')).grid(row=1, column=0, sticky='w', padx=10, pady=5)
        self.upload_title = tk.StringVar()
        ttk.Entry(tab, textvariable=self.upload_title, width=50).grid(row=1, column=1, columnspan=2, padx=10, pady=5, sticky='ew')
        
        # Description
        ttk.Label(tab, text="Description:", font=('Arial', 10, 'bold')).grid(row=2, column=0, sticky='nw', padx=10, pady=5)
        self.upload_description = scrolledtext.ScrolledText(tab, width=50, height=5)
        self.upload_description.grid(row=2, column=1, columnspan=2, padx=10, pady=5, sticky='ew')
        
        # Tags
        ttk.Label(tab, text="Tags (comma-separated):", font=('Arial', 10, 'bold')).grid(row=3, column=0, sticky='w', padx=10, pady=5)
        self.upload_tags = tk.StringVar()
        ttk.Entry(tab, textvariable=self.upload_tags, width=50).grid(row=3, column=1, columnspan=2, padx=10, pady=5, sticky='ew')
        
        # Privacy
        ttk.Label(tab, text="Privacy:", font=('Arial', 10, 'bold')).grid(row=4, column=0, sticky='w', padx=10, pady=5)
        self.upload_privacy = tk.StringVar(value="private")
        privacy_frame = ttk.Frame(tab)
        privacy_frame.grid(row=4, column=1, columnspan=2, sticky='w', padx=10, pady=5)
        ttk.Radiobutton(privacy_frame, text="Private", variable=self.upload_privacy, value="private").pack(side='left', padx=5)
        ttk.Radiobutton(privacy_frame, text="Unlisted", variable=self.upload_privacy, value="unlisted").pack(side='left', padx=5)
        ttk.Radiobutton(privacy_frame, text="Public", variable=self.upload_privacy, value="public").pack(side='left', padx=5)
        
        # Upload button
        ttk.Button(tab, text="Upload Video", command=self.upload_video_action, style='Accent.TButton').grid(row=5, column=1, pady=20)
        
        # Output
        ttk.Label(tab, text="Result:", font=('Arial', 10, 'bold')).grid(row=6, column=0, sticky='nw', padx=10, pady=5)
        self.upload_output = scrolledtext.ScrolledText(tab, width=70, height=10)
        self.upload_output.grid(row=6, column=1, columnspan=2, padx=10, pady=5, sticky='ew')
        
        tab.columnconfigure(1, weight=1)
    
    def create_video_management_tab(self):
        """Tab for video management (list, update, delete)"""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="🎬 Manage Videos")
        
        # List videos section
        list_frame = ttk.LabelFrame(tab, text="List Recent Videos", padding=10)
        list_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        ttk.Label(list_frame, text="Number of videos:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        self.list_max_results = tk.IntVar(value=10)
        ttk.Spinbox(list_frame, from_=1, to=50, textvariable=self.list_max_results, width=10).grid(row=0, column=1, padx=5, pady=5, sticky='w')
        ttk.Button(list_frame, text="List Videos", command=self.list_videos_action).grid(row=0, column=2, padx=5, pady=5)
        
        self.list_output = scrolledtext.ScrolledText(list_frame, width=80, height=8)
        self.list_output.grid(row=1, column=0, columnspan=3, padx=5, pady=5, sticky='ew')
        
        # Update video section
        update_frame = ttk.LabelFrame(tab, text="Update Video Metadata", padding=10)
        update_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        ttk.Label(update_frame, text="Video ID:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        self.update_video_id = tk.StringVar()
        ttk.Entry(update_frame, textvariable=self.update_video_id, width=30).grid(row=0, column=1, padx=5, pady=5, sticky='ew')
        
        ttk.Label(update_frame, text="New Title:").grid(row=1, column=0, sticky='w', padx=5, pady=5)
        self.update_title = tk.StringVar()
        ttk.Entry(update_frame, textvariable=self.update_title, width=30).grid(row=1, column=1, padx=5, pady=5, sticky='ew')
        
        ttk.Label(update_frame, text="New Description:").grid(row=2, column=0, sticky='nw', padx=5, pady=5)
        self.update_description = scrolledtext.ScrolledText(update_frame, width=30, height=3)
        self.update_description.grid(row=2, column=1, padx=5, pady=5, sticky='ew')
        
        ttk.Label(update_frame, text="New Tags:").grid(row=3, column=0, sticky='w', padx=5, pady=5)
        self.update_tags = tk.StringVar()
        ttk.Entry(update_frame, textvariable=self.update_tags, width=30).grid(row=3, column=1, padx=5, pady=5, sticky='ew')
        
        ttk.Label(update_frame, text="Privacy:").grid(row=4, column=0, sticky='w', padx=5, pady=5)
        self.update_privacy = ttk.Combobox(update_frame, values=["", "private", "unlisted", "public"], width=27)
        self.update_privacy.grid(row=4, column=1, padx=5, pady=5, sticky='w')
        
        ttk.Button(update_frame, text="Update Video", command=self.update_video_action).grid(row=5, column=1, pady=10)
        
        self.update_output = scrolledtext.ScrolledText(update_frame, width=80, height=4)
        self.update_output.grid(row=6, column=0, columnspan=2, padx=5, pady=5, sticky='ew')
        
        # Delete video section
        delete_frame = ttk.LabelFrame(tab, text="Delete Video", padding=10)
        delete_frame.pack(fill='x', padx=10, pady=5)
        
        ttk.Label(delete_frame, text="Video ID to delete:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        self.delete_video_id = tk.StringVar()
        ttk.Entry(delete_frame, textvariable=self.delete_video_id, width=30).grid(row=0, column=1, padx=5, pady=5, sticky='ew')
        ttk.Button(delete_frame, text="Delete Video", command=self.delete_video_action).grid(row=0, column=2, padx=5, pady=5)
        
        self.delete_output = scrolledtext.ScrolledText(delete_frame, width=80, height=3)
        self.delete_output.grid(row=1, column=0, columnspan=3, padx=5, pady=5, sticky='ew')
        
        list_frame.columnconfigure(2, weight=1)
        update_frame.columnconfigure(1, weight=1)
        delete_frame.columnconfigure(1, weight=1)
    
    def create_channel_tab(self):
        """Tab for channel information"""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="📺 Channel Info")
        
        ttk.Label(tab, text="Get Your Channel Information", font=('Arial', 12, 'bold')).pack(pady=20)
        
        ttk.Button(tab, text="Get Channel Info", command=self.get_channel_info_action, style='Accent.TButton').pack(pady=10)
        
        self.channel_output = scrolledtext.ScrolledText(tab, width=80, height=20)
        self.channel_output.pack(padx=20, pady=10, fill='both', expand=True)
    
    def create_comments_tab(self):
        """Tab for comment management"""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="💬 Comments")
        
        # Get comments section
        get_frame = ttk.LabelFrame(tab, text="Get Video Comments", padding=10)
        get_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        ttk.Label(get_frame, text="Video ID:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        self.comment_video_id = tk.StringVar()
        ttk.Entry(get_frame, textvariable=self.comment_video_id, width=30).grid(row=0, column=1, padx=5, pady=5, sticky='ew')
        
        ttk.Label(get_frame, text="Max comments:").grid(row=0, column=2, sticky='w', padx=5, pady=5)
        self.comment_max_results = tk.IntVar(value=10)
        ttk.Spinbox(get_frame, from_=1, to=100, textvariable=self.comment_max_results, width=10).grid(row=0, column=3, padx=5, pady=5)
        
        ttk.Button(get_frame, text="Get Comments", command=self.get_comments_action).grid(row=0, column=4, padx=5, pady=5)
        
        self.comments_output = scrolledtext.ScrolledText(get_frame, width=80, height=12)
        self.comments_output.grid(row=1, column=0, columnspan=5, padx=5, pady=5, sticky='ew')
        
        # Reply to comment section
        reply_frame = ttk.LabelFrame(tab, text="Reply to Comment", padding=10)
        reply_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        ttk.Label(reply_frame, text="Comment ID:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        self.reply_comment_id = tk.StringVar()
        ttk.Entry(reply_frame, textvariable=self.reply_comment_id, width=40).grid(row=0, column=1, padx=5, pady=5, sticky='ew')
        
        ttk.Label(reply_frame, text="Your Reply:").grid(row=1, column=0, sticky='nw', padx=5, pady=5)
        self.reply_text = scrolledtext.ScrolledText(reply_frame, width=40, height=4)
        self.reply_text.grid(row=1, column=1, padx=5, pady=5, sticky='ew')
        
        ttk.Button(reply_frame, text="Post Reply", command=self.reply_comment_action).grid(row=2, column=1, pady=10, sticky='e')
        
        self.reply_output = scrolledtext.ScrolledText(reply_frame, width=80, height=3)
        self.reply_output.grid(row=3, column=0, columnspan=2, padx=5, pady=5, sticky='ew')
        
        get_frame.columnconfigure(1, weight=1)
        reply_frame.columnconfigure(1, weight=1)
    
    def create_playlist_tab(self):
        """Tab for playlist management"""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="📋 Playlists")
        
        # Create playlist section
        create_frame = ttk.LabelFrame(tab, text="Create New Playlist", padding=10)
        create_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        ttk.Label(create_frame, text="Playlist Title:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        self.playlist_title = tk.StringVar()
        ttk.Entry(create_frame, textvariable=self.playlist_title, width=40).grid(row=0, column=1, padx=5, pady=5, sticky='ew')
        
        ttk.Label(create_frame, text="Description:").grid(row=1, column=0, sticky='nw', padx=5, pady=5)
        self.playlist_description = scrolledtext.ScrolledText(create_frame, width=40, height=4)
        self.playlist_description.grid(row=1, column=1, padx=5, pady=5, sticky='ew')
        
        ttk.Label(create_frame, text="Privacy:").grid(row=2, column=0, sticky='w', padx=5, pady=5)
        self.playlist_privacy = ttk.Combobox(create_frame, values=["private", "unlisted", "public"], width=37)
        self.playlist_privacy.set("private")
        self.playlist_privacy.grid(row=2, column=1, padx=5, pady=5, sticky='w')
        
        ttk.Button(create_frame, text="Create Playlist", command=self.create_playlist_action).grid(row=3, column=1, pady=10, sticky='e')
        
        self.playlist_create_output = scrolledtext.ScrolledText(create_frame, width=80, height=4)
        self.playlist_create_output.grid(row=4, column=0, columnspan=2, padx=5, pady=5, sticky='ew')
        
        # Add video to playlist section
        add_frame = ttk.LabelFrame(tab, text="Add Video to Playlist", padding=10)
        add_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        ttk.Label(add_frame, text="Playlist ID:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        self.add_playlist_id = tk.StringVar()
        ttk.Entry(add_frame, textvariable=self.add_playlist_id, width=40).grid(row=0, column=1, padx=5, pady=5, sticky='ew')
        
        ttk.Label(add_frame, text="Video ID:").grid(row=1, column=0, sticky='w', padx=5, pady=5)
        self.add_video_id = tk.StringVar()
        ttk.Entry(add_frame, textvariable=self.add_video_id, width=40).grid(row=1, column=1, padx=5, pady=5, sticky='ew')
        
        ttk.Button(add_frame, text="Add to Playlist", command=self.add_to_playlist_action).grid(row=2, column=1, pady=10, sticky='e')
        
        self.playlist_add_output = scrolledtext.ScrolledText(add_frame, width=80, height=4)
        self.playlist_add_output.grid(row=3, column=0, columnspan=2, padx=5, pady=5, sticky='ew')
        
        create_frame.columnconfigure(1, weight=1)
        add_frame.columnconfigure(1, weight=1)
    
    def create_analytics_tab(self):
        """Tab for video analytics"""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="📊 Analytics")
        
        ttk.Label(tab, text="Get Video Statistics and Analytics", font=('Arial', 12, 'bold')).pack(pady=20)
        
        input_frame = ttk.Frame(tab)
        input_frame.pack(pady=10)
        
        ttk.Label(input_frame, text="Video ID:").pack(side='left', padx=5)
        self.analytics_video_id = tk.StringVar()
        ttk.Entry(input_frame, textvariable=self.analytics_video_id, width=40).pack(side='left', padx=5)
        ttk.Button(input_frame, text="Get Analytics", command=self.get_analytics_action).pack(side='left', padx=5)
        
        self.analytics_output = scrolledtext.ScrolledText(tab, width=80, height=20)
        self.analytics_output.pack(padx=20, pady=10, fill='both', expand=True)
    
    def create_auto_upload_tab(self):
        """Tab for automatic upload with AI"""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="🤖 Auto Upload")
        
        ttk.Label(tab, text="AI-Powered Automatic Video Upload", font=('Arial', 12, 'bold')).pack(pady=20)
        
        # Folder selection
        folder_frame = ttk.Frame(tab)
        folder_frame.pack(pady=10)
        
        ttk.Label(folder_frame, text="Videos Folder:").pack(side='left', padx=5)
        self.auto_folder_path = tk.StringVar(value=r"C:\Users\ADMIN\Downloads\automated_vids\standup_vids")
        ttk.Entry(folder_frame, textvariable=self.auto_folder_path, width=50).pack(side='left', padx=5)
        ttk.Button(folder_frame, text="Browse", command=self.browse_folder).pack(side='left', padx=5)
        
        # Privacy selection
        privacy_frame = ttk.Frame(tab)
        privacy_frame.pack(pady=10)
        
        ttk.Label(privacy_frame, text="Upload as:").pack(side='left', padx=5)
        self.auto_privacy = tk.StringVar(value="public")
        ttk.Radiobutton(privacy_frame, text="Private", variable=self.auto_privacy, value="private").pack(side='left', padx=5)
        ttk.Radiobutton(privacy_frame, text="Unlisted", variable=self.auto_privacy, value="unlisted").pack(side='left', padx=5)
        ttk.Radiobutton(privacy_frame, text="Public", variable=self.auto_privacy, value="public").pack(side='left', padx=5)
        
        ttk.Label(tab, text="AI will: 1) Pick random video  2) Generate metadata  3) Upload", 
                 font=('Arial', 9, 'italic')).pack(pady=5)
        
        ttk.Button(tab, text="Start Auto Upload", command=self.auto_upload_action, 
                  style='Accent.TButton').pack(pady=20)
        
        self.auto_output = scrolledtext.ScrolledText(tab, width=80, height=15)
        self.auto_output.pack(padx=20, pady=10, fill='both', expand=True)
    
    def browse_video(self):
        filename = filedialog.askopenfilename(
            title="Select Video File",
            filetypes=[("Video files", "*.mp4 *.avi *.mov *.mkv *.flv *.wmv *.webm"), ("All files", "*.*")]
        )
        if filename:
            self.upload_video_path.set(filename)
    
    def browse_folder(self):
        folder = filedialog.askdirectory(title="Select Videos Folder")
        if folder:
            self.auto_folder_path.set(folder)
    
    def run_agent_action(self, prompt, output_widget):
        """Run agent action in a separate thread"""
        def task():
            try:
                output_widget.delete('1.0', tk.END)
                output_widget.insert(tk.END, "Processing... Please wait...\n\n")
                self.root.update()
                
                response = agent.invoke(
                    {"messages": [{"role": "user", "content": prompt}]},
                    config=self.config,
                    context=self.context
                )
                
                structured = response['structured_response']
                result = f"{structured.response}\n"
                if structured.action_summary:
                    result += f"\nAction Summary: {structured.action_summary}\n"
                
                output_widget.delete('1.0', tk.END)
                output_widget.insert(tk.END, result)
                
            except Exception as e:
                output_widget.delete('1.0', tk.END)
                output_widget.insert(tk.END, f"Error: {str(e)}")
        
        threading.Thread(target=task, daemon=True).start()
    
    def upload_video_action(self):
        video_path = self.upload_video_path.get()
        title = self.upload_title.get()
        description = self.upload_description.get('1.0', tk.END).strip()
        tags = self.upload_tags.get()
        privacy = self.upload_privacy.get()
        
        if not video_path or not title:
            messagebox.showerror("Error", "Video path and title are required!")
            return
        
        prompt = f"Upload the video at '{video_path}' with title '{title}', description '{description}', tags '{tags}', and privacy '{privacy}'"
        self.run_agent_action(prompt, self.upload_output)
    
    def list_videos_action(self):
        max_results = self.list_max_results.get()
        prompt = f"List my {max_results} most recent videos"
        self.run_agent_action(prompt, self.list_output)
    
    def update_video_action(self):
        video_id = self.update_video_id.get()
        if not video_id:
            messagebox.showerror("Error", "Video ID is required!")
            return
        
        title = self.update_title.get()
        description = self.update_description.get('1.0', tk.END).strip()
        tags = self.update_tags.get()
        privacy = self.update_privacy.get()
        
        parts = []
        if title:
            parts.append(f"title '{title}'")
        if description:
            parts.append(f"description '{description}'")
        if tags:
            parts.append(f"tags '{tags}'")
        if privacy:
            parts.append(f"privacy '{privacy}'")
        
        if not parts:
            messagebox.showerror("Error", "At least one field to update is required!")
            return
        
        prompt = f"Update video {video_id} with {', '.join(parts)}"
        self.run_agent_action(prompt, self.update_output)
    
    def delete_video_action(self):
        video_id = self.delete_video_id.get()
        if not video_id:
            messagebox.showerror("Error", "Video ID is required!")
            return
        
        if not messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete video {video_id}?"):
            return
        
        prompt = f"Delete video {video_id}"
        self.run_agent_action(prompt, self.delete_output)
    
    def get_channel_info_action(self):
        prompt = "Show me my channel information including statistics"
        self.run_agent_action(prompt, self.channel_output)
    
    def get_comments_action(self):
        video_id = self.comment_video_id.get()
        if not video_id:
            messagebox.showerror("Error", "Video ID is required!")
            return
        
        max_results = self.comment_max_results.get()
        prompt = f"Get {max_results} comments from video {video_id}"
        self.run_agent_action(prompt, self.comments_output)
    
    def reply_comment_action(self):
        comment_id = self.reply_comment_id.get()
        reply_text = self.reply_text.get('1.0', tk.END).strip()
        
        if not comment_id or not reply_text:
            messagebox.showerror("Error", "Comment ID and reply text are required!")
            return
        
        prompt = f"Reply to comment {comment_id} with text '{reply_text}'"
        self.run_agent_action(prompt, self.reply_output)
    
    def create_playlist_action(self):
        title = self.playlist_title.get()
        if not title:
            messagebox.showerror("Error", "Playlist title is required!")
            return
        
        description = self.playlist_description.get('1.0', tk.END).strip()
        privacy = self.playlist_privacy.get()
        
        prompt = f"Create a playlist with title '{title}', description '{description}', and privacy '{privacy}'"
        self.run_agent_action(prompt, self.playlist_create_output)
    
    def add_to_playlist_action(self):
        playlist_id = self.add_playlist_id.get()
        video_id = self.add_video_id.get()
        
        if not playlist_id or not video_id:
            messagebox.showerror("Error", "Both Playlist ID and Video ID are required!")
            return
        
        prompt = f"Add video {video_id} to playlist {playlist_id}"
        self.run_agent_action(prompt, self.playlist_add_output)
    
    def get_analytics_action(self):
        video_id = self.analytics_video_id.get()
        if not video_id:
            messagebox.showerror("Error", "Video ID is required!")
            return
        
        prompt = f"Get analytics and statistics for video {video_id}"
        self.run_agent_action(prompt, self.analytics_output)
    
    def auto_upload_action(self):
        folder = self.auto_folder_path.get()
        privacy = self.auto_privacy.get()
        
        if not folder:
            messagebox.showerror("Error", "Videos folder is required!")
            return
        
        prompt = f"""Please do the following:
1. Get a random video from the folder '{folder}'
2. Based on the video filename, generate:
   - An engaging, catchy title
   - A compelling description (2-3 sentences) that will attract viewers
   - Relevant tags
3. Upload the video to YouTube as {privacy.upper()} with the generated metadata

Make sure the title is engaging and the description encourages viewers to watch!"""
        
        self.run_agent_action(prompt, self.auto_output)


if __name__ == "__main__":
    root = tk.Tk()
    app = YouTubeManagerUI(root)
    root.mainloop()
