import os
import json
import yt_dlp
from faster_whisper import WhisperModel
from google import genai

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

def download_video(url, filename="raw_video.mp4"):
    ydl_opts = {
        'format': 'bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]',
        'outtmpl': filename,
        'quiet': True,
        'no_warnings': True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    return filename

def transcribe_with_words(video_path):
    print("🎙️ [Hunter Skill] Transcribing audio with exact word timestamps...")
    model = WhisperModel("base", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(video_path, word_timestamps=True)

    full_transcript = ""
    all_words = []

    for seg in segments:
        full_transcript += f"[{seg.start:.2f} - {seg.end:.2f}]: {seg.text}\n"
        if seg.words:
            for w in seg.words:
                all_words.append({
                    "word": w.word.strip(),
                    "start": w.start,
                    "end": w.end
                })
    return full_transcript, all_words

def extract_viral_hooks(transcript, clips_count=2):
    print("🧠 [Hunter Skill] Gemini is analyzing psychology & viral hooks...")
    prompt = f"""
    You are an elite TikTok & YouTube Shorts viral editor.
    Analyze the transcript below and extract the TOP {clips_count} most viral segments.
    
    RULES FOR VIRAL SELECTION:
    1. Each clip MUST be between 25 and 50 seconds long.
    2. The FIRST 3 SECONDS must be an explosive hook (shocking statement, strong opinion, emotional peak, or intense story).
    3. The clip must have a complete thought/payoff at the end so viewers watch till the end.
    4. Return ONLY a valid JSON array. No markdown, no backticks, no extra text.

    JSON FORMAT:
    [
      {{
        "start": 120.5,
        "end": 155.0,
        "viral_title": "Short_Catchy_Filename_Without_Spaces"
      }}
    ]

    TRANSCRIPT:
    {transcript[:35000]}
    """
    response = client.models.generate_content(
        model='gemini-3.5-flash-lite',
        contents=prompt,
    )
    raw_json = response.text.strip()
    if raw_json.startswith("```"):
        raw_json = raw_json.split("```")[1]
        if raw_json.startswith("json"):
            raw_json = raw_json[4:]
    return json.loads(raw_json.strip())
