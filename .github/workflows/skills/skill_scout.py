import os
import random
import yt_dlp
from google import genai

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

def get_viral_source_video(niche="Football"):
    prompt = f"""
    You are a viral content researcher. Give me ONE famous, high-energy, controversial, or inspiring celebrity/athlete/entrepreneur in the '{niche}' niche who has viral English podcast interviews or speeches on YouTube.
    Return ONLY a YouTube search query (3 to 5 words max). Example: Cristiano Ronaldo full interview
    Do not include quotes or extra text.
    """
    response = client.models.generate_content(
        model='gemini-2.5-flash',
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
            # اختيار فيديوهات بين 5 دقائق و 60 دقيقة لضمان سرعة التحميل وجودة المحتوى
            if 300 <= duration <= 3600:
                valid_videos.append(entry)

        if not valid_videos:
            raise Exception("No suitable videos found. Try another niche.")

        chosen = random.choice(valid_videos[:4])
        video_url = f"https://youtube.com{chosen['id']}"
        print(f"🎯 [Scout Skill] Selected: {chosen['title']} ({video_url})")
        return video_url, chosen['title']
