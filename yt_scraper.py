import os
import requests
import json  # Import the built-in json module
from googleapiclient.discovery import build

# --- Configuration ---

# Open the JSON file and load the data
with open('config.json', 'r') as file:
    config = json.load(file)

# Extract the API key from the loaded JSON data
API_KEY = config['YOUTUBE_API_KEY'] 

YOUTUBE_API_SERVICE_NAME = 'youtube'
YOUTUBE_API_VERSION = 'v3'

def get_channel_id(youtube, channel_name):
    """Searches for a channel by name and returns its ID."""
    request = youtube.search().list(
        part="snippet",
        type="channel",
        q=channel_name,
        maxResults=1
    )
    response = request.execute()
    
    if response['items']:
        return response['items'][0]['snippet']['channelId']
    return None

def get_uploads_playlist_id(youtube, channel_id):
    """Gets the ID for the channel's hidden 'Uploads' playlist."""
    request = youtube.channels().list(
        part="contentDetails",
        id=channel_id
    )
    response = request.execute()
    
    if response['items']:
        return response['items'][0]['contentDetails']['relatedPlaylists']['uploads']
    return None

def download_thumbnails(channel_name):
    youtube = build(YOUTUBE_API_SERVICE_NAME, YOUTUBE_API_VERSION, developerKey=API_KEY)
    
    print(f"\nSearching for channel: {channel_name}...")
    channel_id = get_channel_id(youtube, channel_name)
    
    if not channel_id:
        print("❌ Channel not found. Try being more specific with the name.")
        return

    uploads_playlist_id = get_uploads_playlist_id(youtube, channel_id)
    
    if not uploads_playlist_id:
        print("❌ Could not find the uploads playlist for this channel.")
        return

    print(f"✅ Found channel! Fetching video thumbnails...")
    
    # Create a safe folder name based on the channel
    safe_folder_name = "".join([c for c in channel_name if c.isalpha() or c.isdigit() or c==' ']).rstrip()
    os.makedirs(f"{safe_folder_name}_thumbnails", exist_ok=True)
    
    next_page_token = None
    video_count = 0
    
    # Paginate through the uploads playlist (50 videos at a time)
    while True:
        request = youtube.playlistItems().list(
            part="snippet",
            playlistId=uploads_playlist_id,
            maxResults=50,
            pageToken=next_page_token
        )
        response = request.execute()
        
        for item in response['items']:
            title = item['snippet']['title']
            # Clean the video title so it can be saved as a valid filename
            safe_title = "".join([c for c in title if c.isalpha() or c.isdigit() or c==' ']).rstrip()
            if not safe_title:
                safe_title = f"video_{video_count}"
                
            thumbnails = item['snippet']['thumbnails']
            
            # Grab the highest resolution thumbnail available
            if 'maxres' in thumbnails:
                url = thumbnails['maxres']['url']
            elif 'high' in thumbnails:
                url = thumbnails['high']['url']
            elif 'medium' in thumbnails:
                url = thumbnails['medium']['url']
            else:
                url = thumbnails['default']['url']
            
            try:
                # Download and save the image
                img_data = requests.get(url).content
                with open(f"{safe_folder_name}_thumbnails/{safe_title}.jpg", 'wb') as handler:
                    handler.write(img_data)
                video_count += 1
                print(f"Downloaded: {safe_title}.jpg")
            except Exception as e:
                print(f"⚠️ Failed to download '{title}': {e}")
        
        # Check if there are more pages of videos
        next_page_token = response.get('nextPageToken')
        if not next_page_token:
            break
            
    print(f"\n🎉 Finished! Successfully downloaded {video_count} thumbnails to the '{safe_folder_name}_thumbnails' folder.")

if __name__ == "__main__":
    target_channel = input("Enter the YouTube channel name (e.g., MKBHD, MrBeast): ")
    download_thumbnails(target_channel)

