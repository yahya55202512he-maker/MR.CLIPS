import os
import random
import yt_dlp
from google import genai

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

def get_viral_source_video(niche="YouTubers"):
    prompt = f"""
    Give me ONE famous viral YouTuber or Streamer in '{niche}' (like IShowSpeed, Kai Cenat, MrBeast, Sidemen, Beta Squad, Logan Paul, Adin Ross).
    Return ONLY a 3 to 4 words YouTube search query to find their funny or viral stream/podcast videos.
    Example: Kai Cenat stream highlights
    """
    response = client.models.generate_content(
        model='gemini-3.5-flash-lite',
        contents=prompt,
    )
    query = response.text.strip().replace('"', '')
    print(f"🔍 [Scout Skill] Searching YouTube for: {query}")

    ydl_opts = {
        'quiet': True,
        'extract_flat': True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(f"ytsearch10:{query}", download=False)
        valid_videos = []
        for entry in info.get('entries', []):
            duration = entry.get('duration') or 0
            if 300 <= duration <= 3600:
                valid_videos.append(entry)

        if not valid_videos:
            raise Exception("No suitable videos found. Try another niche.")

        chosen = random.choice(valid_videos[:4])
        video_url = f"https://youtube.com{chosen['id']}"
        print(f"🎯 [Scout Skill] Selected: {chosen['title']} ({video_url})")
        return video_url, chosen['title']
