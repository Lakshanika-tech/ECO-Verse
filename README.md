# EchoVerse — Hackathon MVP

This is a minimal Streamlit prototype for the EchoVerse hackathon project:
- Uses **IBM watsonx (Granite)** for tone-adaptive text rewriting.
- Uses **IBM Watson Text-to-Speech** to generate MP3 audio.
- Streamlit frontend for quick demo: paste/upload text → select tone → generate audio.

## Files
- `app.py` — main Streamlit app
- `requirements.txt` — Python dependencies
- `.env.example` — copy to `.env` and add your IBM credentials
- `sample_input.txt` — short example text (optional)

## Quick setup (local machine)
1. Create an IBM Cloud account and add:
   - watsonx (foundation models) access; note your API key, URL, and project_id
   - Watson Text to Speech service; note its API key and service URL

2. Copy `.env.example` to `.env` and fill values.

3. Install Python deps:
   ```
   pip install -r requirements.txt
   ```

4. Run the Streamlit app:
   ```
   streamlit run app.py
   ```

## Notes and troubleshooting
- Ensure your watsonx project_id and region are correct.
- If TTS voice names differ in your region, call `tts.list_voices().get_result()` to see available voices.
- For large texts, the app chunks input for the LLM. If TTS fails due to length, chunk the audio synthesis.

Good luck — run the demo and prepare a 60–90s live demo for judges: paste text, choose tone, hit generate, and play audio.