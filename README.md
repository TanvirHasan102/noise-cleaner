# Audio Noise Cleaner Web App

This is a simple Streamlit web app that lets a user:
- upload an audio or video file
- run your noise reduction pipeline in the background
- download the cleaned WAV output

## What the app does
1. Extracts audio from the uploaded file using FFmpeg
2. Converts it to mono WAV at 16 kHz
3. Applies a high-pass filter
4. Takes the first few seconds as the noise profile
5. Runs `noisereduce`
6. Boosts loudness using RMS gain
7. Applies a soft limiter and final safety normalization
8. Returns a cleaned `.wav` file

## Files
- `app.py` -> main Streamlit app
- `requirements.txt` -> Python packages needed for deployment

## Run locally

### 1. Create a virtual environment
Windows:
```bash
python -m venv venv
venv\Scripts\activate
```

Mac/Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Start the app
```bash
streamlit run app.py
```

### 4. Open in browser
Streamlit will show a local URL, usually:
`http://localhost:8501`

## Deploy free on Streamlit Community Cloud
1. Create a GitHub repository
2. Upload `app.py` and `requirements.txt`
3. Go to Streamlit Community Cloud
4. Sign in with GitHub
5. Click create app
6. Choose your repo, branch, and `app.py`
7. Deploy

Your public site will be on a `streamlit.app` URL.

## Important note
This version returns cleaned audio as a WAV file.
It does not put the cleaned audio back into the original video.
If you want, that can be added later.
