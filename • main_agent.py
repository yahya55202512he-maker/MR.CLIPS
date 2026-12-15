import os
import re
from skills.skill_scout import get_viral_source_video
from skills.skills.skill_hunter import download_video, transcribe_with_words, extract_viral_hooks
from skills.skills.skills.skill_editor import render_viral_short

def main():
    niche = os.environ.get("NICHE", "Football")
    clips_count = int(os.environ.get("CLIPS_COUNT", "2"))
    os.makedirs("output_shorts", exist_ok=True)

    print(f"🚀 Starting AI Viral Agent | Niche: {niche} | Target Clips: {clips_count}")

    # 1. البحث عن فيديو مشهور
    video_url, title = get_viral_source_video(niche)

    # 2. تحميل الفيديو وتفريغ الصوت
    raw_file = download_video(video_url)
    transcript, all_words = transcribe_with_words(raw_file)

    # 3. استخراج أقوى المقاطع بالذكاء الاصطناعي
    hooks = extract_viral_hooks(transcript, clips_count=clips_count)

    # 4. مونتاج كل مقطع وإخراجه بجودة عالية
    for idx, hook in enumerate(hooks, start=1):
        safe_title = re.sub(r'[^a-zA-Z0-9_-]', '', hook.get('viral_title', f'Clip_{idx}'))
        out_path = f"output_shorts/{idx}_{safe_title}.mp4"
        render_viral_short(
            video_path=raw_file,
            start=float(hook['start']),
            end=float(hook['end']),
            all_words=all_words,
            output_file=out_path
        )

    print("🎉 ALL VIRAL SHORTS ARE READY FOR DOWNLOAD!")

if __name__ == "__main__":
    main()
