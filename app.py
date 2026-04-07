import os
import tempfile
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
import noisereduce as nr
import streamlit as st
from scipy.signal import butter, lfilter
import imageio_ffmpeg

st.set_page_config(page_title="Audio Noise Cleaner", page_icon="🎧", layout="centered")

MAX_FILE_MB = 200
SUPPORTED_EXTENSIONS = ["mp3", "wav", "m4a", "mp4", "mov", "mkv", "avi", "webm"]


def rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(x**2) + 1e-9))



def highpass_filter(data: np.ndarray, cutoff: float = 80, fs: int = 16000, order: int = 4) -> np.ndarray:
    nyquist = 0.5 * fs
    normal_cutoff = cutoff / nyquist
    b, a = butter(order, normal_cutoff, btype="high", analog=False)
    return lfilter(b, a, data)



def soft_limiter(x: np.ndarray, limit: float = 0.95) -> np.ndarray:
    return np.tanh(x / limit) * limit



def extract_audio_to_wav(input_path: str, output_wav_path: str, sample_rate: int = 16000) -> None:
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe,
        "-y",
        "-i",
        input_path,
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        str(sample_rate),
        "-ac",
        "1",
        output_wav_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr or "FFmpeg failed while extracting audio.")



def clean_audio_pipeline(
    input_media_path: str,
    output_wav_path: str,
    cutoff: int,
    noise_seconds: float,
    target_rms: float,
    stationary: bool,
    prop_decrease: float,
) -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        extracted_audio = os.path.join(tmpdir, "extracted_audio.wav")
        extract_audio_to_wav(input_media_path, extracted_audio)

        audio, sr = sf.read(extracted_audio)
        audio = audio.astype(np.float32)

        filtered_audio = highpass_filter(audio, cutoff=cutoff, fs=sr)

        noise_samples = max(1, int(noise_seconds * sr))
        noise_clip = filtered_audio[:noise_samples]

        reduced_audio = nr.reduce_noise(
            y=filtered_audio,
            sr=sr,
            y_noise=noise_clip,
            prop_decrease=prop_decrease,
            stationary=stationary,
        )

        current_rms = rms(reduced_audio)
        gain = target_rms / (current_rms + 1e-9)
        boosted_audio = reduced_audio * gain

        limited_audio = soft_limiter(boosted_audio, limit=0.95)

        peak = np.max(np.abs(limited_audio))
        if peak > 0.99:
            limited_audio = limited_audio / peak * 0.95

        sf.write(output_wav_path, limited_audio, sr, subtype="PCM_16")


st.title("🎧 Audio Noise Cleaner")
st.write(
    "Upload an audio or video file. The app extracts the audio, reduces noise, makes the voice louder, and gives you a cleaned WAV file to download."
)

with st.expander("What this app does"):
    st.markdown(
        """
- Accepts audio or video files
- Extracts mono 16 kHz WAV audio
- Applies a high-pass filter
- Uses the first few seconds as the noise profile
- Runs noise reduction
- Boosts loudness safely
- Returns a cleaned `.wav` file
        """
    )

uploaded_file = st.file_uploader(
    "Upload your file",
    type=SUPPORTED_EXTENSIONS,
    help="Supported: mp3, wav, m4a, mp4, mov, mkv, avi, webm",
)

col1, col2 = st.columns(2)
with col1:
    cutoff = st.slider("High-pass cutoff (Hz)", 40, 200, 80, 5)
    noise_seconds = st.slider("Noise sample length (seconds)", 0.5, 5.0, 2.0, 0.5)
with col2:
    target_rms = st.slider("Output loudness target", 0.05, 0.30, 0.15, 0.01)
    prop_decrease = st.slider("Noise reduction strength", 0.1, 1.0, 1.0, 0.1)

stationary = st.checkbox("Use stationary noise mode", value=True)

if uploaded_file is not None:
    file_size_mb = uploaded_file.size / (1024 * 1024)
    st.caption(f"Uploaded file size: {file_size_mb:.2f} MB")

    if file_size_mb > MAX_FILE_MB:
        st.error(f"File too large. Please upload a file smaller than {MAX_FILE_MB} MB.")
    else:
        original_suffix = Path(uploaded_file.name).suffix or ".bin"

        if st.button("Process file", type="primary"):
            with st.spinner("Processing your file..."):
                try:
                    with tempfile.TemporaryDirectory() as tmpdir:
                        input_path = os.path.join(tmpdir, f"input{original_suffix}")
                        output_path = os.path.join(tmpdir, "cleaned_audio.wav")

                        with open(input_path, "wb") as f:
                            f.write(uploaded_file.getbuffer())

                        clean_audio_pipeline(
                            input_media_path=input_path,
                            output_wav_path=output_path,
                            cutoff=cutoff,
                            noise_seconds=noise_seconds,
                            target_rms=target_rms,
                            stationary=stationary,
                            prop_decrease=prop_decrease,
                        )

                        with open(output_path, "rb") as f:
                            cleaned_bytes = f.read()

                    st.success("Done. Your cleaned file is ready.")
                    st.download_button(
                        label="Download cleaned WAV",
                        data=cleaned_bytes,
                        file_name="cleaned_audio.wav",
                        mime="audio/wav",
                    )
                except Exception as e:
                    st.error(f"Processing failed: {e}")

st.divider()
st.markdown(
    """
How to deploy for free:
1. Put `app.py` and `requirements.txt` in a GitHub repository.
2. Sign in to Streamlit Community Cloud with GitHub.
3. Choose your repo and set `app.py` as the main file.
4. Deploy.
    """
)
