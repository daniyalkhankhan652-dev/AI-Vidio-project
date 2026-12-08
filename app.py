import os
import re
import asyncio
import tempfile
from pathlib import Path

import streamlit as st
import fitz  # PyMuPDF
from PIL import Image, ImageDraw, ImageFont
import edge_tts
from moviepy import ImageClip, AudioFileClip, concatenate_videoclips

try:
    from google import genai
except ImportError:
    genai = None

st.set_page_config(page_title="PDF to AI Video", page_icon="🎬", layout="centered")
st.title("📄 PDF to AI Video Generator")
st.write("Upload a PDF and turn its main points into a narrated slideshow video.")

api_key = os.getenv("GEMINI_API_KEY", "")
uploaded_pdf = st.file_uploader("Upload your PDF", type=["pdf"])
language = st.selectbox("Narration language", ["English", "Urdu"])
voice = "en-US-AriaNeural" if language == "English" else "ur-PK-UzmaNeural"
max_pages = st.slider("Pages to read", 1, 30, 8)
if st.button("🎬 Generate video", type="primary", disabled=uploaded_pdf is None):
    with st.spinner("Reading your PDF..."):
        pdf_bytes = uploaded_pdf.getvalue()
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        page_text = [page.get_text("text") for page in doc[:max_pages]]
        full_text = "\n".join(page_text)
        full_text = re.sub(r"\s+", " ", full_text).strip()

    if len(full_text) < 80:
        st.error("Not enough selectable text was found. This app currently needs a text-based PDF, not a scanned PDF.")
        st.stop()

    with st.spinner("Preparing the video script..."):
        script_text = ""
        if api_key and genai:
            try:
                client = genai.Client(api_key=api_key)
                prompt = (
                    "Create a short educational video script from the PDF text below. "
                    "Write in " + language + ". Use simple language. "
                    "Return 5 to 8 short scenes. Put each scene on a separate paragraph. "
                    "Each scene should be 1 or 2 sentences. Do not add scene labels.\n\n"
                    + full_text[:18000]
                )
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt
                )
                script_text = response.text or ""
            except Exception as e:
                st.warning(f"Gemini could not be reached; using an automatic summary instead. Details: {e}")
        if not script_text.strip():
            sentences = re.split(r"(?<=[.!?۔])\s+", full_text)
            sentences = [s.strip() for s in sentences if len(s.strip()) > 25]
            script_text = "\n\n".join(sentences[:7])

    scenes = [s.strip() for s in re.split(r"\n\s*\n", script_text) if s.strip()]
    if not scenes:
        scenes = [script_text[:700]]

    async def make_voice(text, output_path):
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(output_path))

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        clips = []
        progress = st.progress(0, text="Creating narration and video scenes...")
        for i, scene in enumerate(scenes[:8]):
            audio_path = tmp_path / f"voice_{i}.mp3"
            image_path = tmp_path / f"scene_{i}.png"
            asyncio.run(make_voice(scene, audio_path))

            # Create a simple readable slide for each scene.
            canvas = Image.new("RGB", (1280, 720), (20, 31, 52))
            draw = ImageDraw.Draw(canvas)
            try:
                font = ImageFont.truetype("DejaVuSans.ttf", 42)
                small_font = ImageFont.truetype("DejaVuSans.ttf", 24)
            except OSError:
                font = ImageFont.load_default()
                small_font = ImageFont.load_default()

            draw.rounded_rectangle((55, 55, 1225, 665), radius=28, outline=(90, 160, 230), width=4)
            draw.text((90, 90), f"PDF EXPLAINER  •  SCENE {i + 1}", font=small_font, fill=(130, 205, 255))

            words = scene.split()
            lines, line = [], ""
            for word in words:
                test = (line + " " + word).strip()
                if draw.textbbox((0, 0), test, font=font)[2] < 1080:
                    line = test
                else:
                    if line:
                        lines.append(line)
                    line = word
            if line:
                lines.append(line)
            y = 230
            for line in lines[:7]:
                draw.text((95, y), line, font=font, fill="white")
                y += 62
            draw.text((95, 610), "Generated from your uploaded PDF", font=small_font, fill=(180, 195, 215))
            canvas.save(image_path)

            audio_clip = AudioFileClip(str(audio_path))
            video_clip = ImageClip(str(image_path)).with_duration(audio_clip.duration).with_audio(audio_clip)
            clips.append(video_clip)
            progress.progress((i + 1) / min(len(scenes), 8), text=f"Created scene {i + 1}")

        final_clip = concatenate_videoclips(clips, method="compose")
        output_file = tmp_path / "pdf_explainer_video.mp4"
        final_clip.write_videofile(
            str(output_file),
            fps=24,
            codec="libx264",
            audio_codec="aac",
            logger=None
        )
        video_bytes = output_file.read_bytes()
        final_clip.close()
        for clip in clips:
            clip.close()

    st.success("Your video is ready!")
    st.video(video_bytes)
    st.download_button(
        "⬇️ Download MP4 video",
        data=video_bytes,
        file_name="pdf_explainer_video.mp4",
        mime="video/mp4"
    )

st.caption("Free-use note: video rendering is local; online AI narration and optional Gemini script generation require internet. Add GEMINI_API_KEY as a Streamlit secret or environment variable to enable Gemini.")
