import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import VideoFileClip, ImageClip, CompositeVideoClip

def get_face_center_x(video_path, start_time, end_time, frame_width):
    cap = cv2.VideoCapture(video_path)
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    
    sample_times = np.linspace(start_time + 1, end_time - 1, num=8)
    x_centers = []

    for t in sample_times:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ret, frame = cap.read()
        if not ret:
            continue
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 4)
        if len(faces) > 0:
            # أخذ أكبر وجه في الشاشة
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
            x_centers.append(x + w / 2)

    cap.release()
    if x_centers:
        return int(np.median(x_centers))
    return frame_width // 2

def create_caption_image(text, width=1080, height=300, highlight=True):
    img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font_size = 78
    try:
        font = ImageFont.truetype(font_path, font_size)
    except:
        font = ImageFont.load_default()

    text = text.upper()
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]

    x = (width - text_w) // 2
    y = (height - text_h) // 2

    # رسم حدود سوداء سميكة (Stroke) لوضوح القراءة
    stroke_width = 6
    fill_color = (255, 230, 0, 255) if highlight else (255, 255, 255, 255)

    draw.text(
        (x, y),
        text,
        font=font,
        fill=fill_color,
        stroke_width=stroke_width,
        stroke_fill=(0, 0, 0, 255)
    )
    return np.array(img)

def render_viral_short(video_path, start, end, all_words, output_file):
    print(f"🎬 [Editor Skill] Rendering {output_file} ({start}s -> {end}s)...")
    clip = VideoFileClip(video_path).subclip(start, end)
    
    # 1. قص الفيديو لمقاس 9:16 مع تتبع الوجه
    orig_w, orig_h = clip.size
    target_w = int(orig_h * (9 / 16))
    if target_w % 2 != 0:
        target_w -= 1

    center_x = get_face_center_x(video_path, start, end, orig_w)
    x1 = max(0, min(orig_w - target_w, center_x - target_w // 2))
    
    cropped = clip.crop(x1=x1, y1=0, x2=x1 + target_w, y2=orig_h)
    resized = cropped.resize(height=1920)
    if resized.w > 1080:
        resized = resized.crop(x_center=resized.w / 2, width=1080, height=1920)

    # 2. إضافة Zoom خفيف وتدريجي لتجنب حقوق النشر وزيادة التفاعل
    zoomed = resized.resize(lambda t: 1.0 + 0.04 * (t / clip.duration))

    # 3. تجهيز الترجمة الديناميكية (كل 2 إلى 3 كلمات مع بعض)
    clip_words = [w for w in all_words if w['start'] >= start and w['end'] <= end]
    caption_clips = []
    
    chunk_size = 2
    for i in range(0, len(clip_words), chunk_size):
        chunk = clip_words[i:i + chunk_size]
        if not chunk:
            continue
        phrase = " ".join([w['word'] for w in chunk])
        c_start = chunk[0]['start'] - start
        c_end = chunk[-1]['end'] - start
        duration = max(0.15, c_end - c_start)

        is_highlight = (i // chunk_size) % 2 == 0
        img_array = create_caption_image(phrase, highlight=is_highlight)
        
        txt_clip = (ImageClip(img_array)
                    .set_start(c_start)
                    .set_duration(duration)
                    .set_position(('center', 1250)))
        caption_clips.append(txt_clip)

    final = CompositeVideoClip([zoomed] + caption_clips, size=(1080, 1920))
    final.write_videofile(
        output_file,
        fps=30,
        codec="libx264",
        audio_codec="aac",
        threads=4,
        preset="fast",
        logger=None
    )
    clip.close()
    final.close()
    print(f"✅ [Editor Skill] Saved: {output_file}")
