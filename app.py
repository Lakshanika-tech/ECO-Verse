# app.py (Hugging Face + fallback gTTS Streamlit app)
import os, re, io, time
import streamlit as st
import requests
from dotenv import load_dotenv
from gtts import gTTS

load_dotenv()

HF_API_KEY = os.getenv("HF_API_KEY")
print("DEBUG >>> HF_API_KEY:", HF_API_KEY)

st.set_page_config(page_title="EchoVerse (Hugging Face)", layout="centered")
st.title("EchoVerse — Hugging Face + TTS (Hackathon MVP)")
# --- Sidebar options (toggle HF or local demo) ---
st.sidebar.title("Options")
use_hf = st.sidebar.checkbox("Use Hugging Face", value=True)
gen_model = st.sidebar.text_input("Text-gen model id (HF)", value="gpt2")
tts_model = st.sidebar.text_input("TTS model id (HF)", value="espnet/kan-bayashi_ljspeech")
st.markdown("Paste text, choose tone → rewrite → play/download audio. Uses Hugging Face; falls back to gTTS if needed.")

# --- Utilities ---
def chunk_text(text, max_chars=1800):
    sents = re.split(r'(?<=[\.\?\!])\s+', text)
    chunks, cur = [], ""
    for s in sents:
        if len(cur) + len(s) + 1 > max_chars:
            if cur:
                chunks.append(cur.strip())
            cur = s
        else:
            cur += " " + s
    if cur.strip():
        chunks.append(cur.strip())
    return chunks

# --- Hugging Face text generation ---
def hf_generate(text, tone, model="gpt2"):
    """
    Use HF Inference API to rewrite text in the requested tone.
    Default model: google/flan-t5-small (reliable & fast).
    """
    if not HF_API_KEY:
        raise RuntimeError("HF API key missing.")
    headers = {
        "Authorization": f"Bearer {HF_API_KEY}",
        "Content-Type": "application/json"
    }
    prompt = (f"Rewrite the following text preserving meaning but changing the tone to '{tone}'. "
              f"Keep details and length similar. Input: {text}")
    url = f"https://api-inference.huggingface.co/models/{model}"
    payload = {"inputs": prompt, "parameters": {"max_new_tokens": 150}}
    r = requests.post(url, headers=headers, json=payload, timeout=60)
    if r.status_code != 200:
        print("DEBUG >>> HF response:", r.status_code, r.text)
        raise RuntimeError(f"Hugging Face generation error {r.status_code}: {r.text}")
    res = r.json()
    # Most HF text models return a list like: [{"generated_text": "..."}]
    if isinstance(res, list) and res and isinstance(res[0], dict):
        return res[0].get("generated_text") or str(res)
    if isinstance(res, dict) and "generated_text" in res:
        return res["generated_text"]
    return str(res)
# --- Hugging Face TTS (optional, model must support audio output) ---
def hf_tts(text, model="espnet/kan-bayashi_ljspeech"):
    """
    Calls HF inference API for a TTS model that returns audio bytes.
    NOTE: The exact model id must support audio output. If it doesn't, this will fail.
    """
    if not HF_API_KEY:
        raise RuntimeError("HF API key missing.")
    headers = {"Authorization": f"Bearer {HF_API_KEY}"}
    url = f"https://api-inference.huggingface.co/models/{model}"
    r = requests.post(url, headers=headers, json={"inputs": text}, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"Hugging Face TTS error {r.status_code}: {r.text}")
    ct = r.headers.get("content-type", "")
    if ct.startswith("audio/") or ct == "application/octet-stream":
        return r.content
    # some models return json with an error
    raise RuntimeError("HF TTS returned non-audio response.")

# --- Local fallback TTS using gTTS ---
def gtts_synthesize(text, lang="en"):
    mp3_fp = io.BytesIO()
    tts = gTTS(text=text, lang=lang, slow=False)
    tts.write_to_fp(mp3_fp)
    mp3_fp.seek(0)
    return mp3_fp.read()

# --- Simple local demo rewrite (if no HF key) ---
def demo_rewrite(text, tone):
    # Very basic demo rewrite — not AI quality, only for backup offline demo.
    if tone.lower().startswith("inspir"):
        return text + "\n\n(Imagine this rewritten in an inspiring tone.)"
    if tone.lower().startswith("susp"):
        return " ".join([s.strip() for s in text.split('.')])[:800] + "\n\n(Imagine this in a suspenseful tone.)"
    return text  # neutral returns original

# --- Streamlit UI ---
col1, col2 = st.columns([3,1])
with col1:
    text_input = st.text_area("Paste text (or upload .txt)", height=260)
    uploaded = st.file_uploader("Upload .txt file", type=["txt"])
    if uploaded and not text_input:
        try:
            text_input = uploaded.read().decode("utf-8")
        except:
            st.error("Could not read uploaded file.")

with col2:
    tone = st.selectbox("Tone", ["Neutral", "Suspenseful", "Inspiring"])
    use_hf = st.checkbox("Use Hugging Face (if key present)", value=True)
    # model choices (user can modify)
    gen_model = st.text_input("Text-gen model id (HF)", value="google/flan-t5-large")
    tts_model = st.text_input("TTS model id (HF)", value="espnet/kan-bayashi_ljspeech")

if not text_input:
    st.info("Paste text or upload sample_input.txt to start.")
    st.stop()

if st.button("Generate Audiobook"):
    try:
        # --- 1) Rewrite (either HF or local fallback) ---
        if use_hf and HF_API_KEY:
            with st.spinner("Rewriting with Hugging Face..."):
                chunks = chunk_text(text_input)
                rewritten_parts = []
                for ch in chunks:
                    rewritten_parts.append(hf_generate(ch, tone, model=gen_model))
                rewritten = "\n\n".join(rewritten_parts)
        else:
            with st.spinner("Using local fallback rewrite..."):
                # demo_rewrite must exist; it returns a simple fallback rewrite
                rewritten = demo_rewrite(text_input, tone)

        st.success("Rewrite ready")
        st.subheader("Original vs Rewritten")
        ocol, rcol = st.columns(2)
        ocol.write("Original")
        ocol.write(text_input[:10000])
        rcol.write("Rewritten")
        rcol.write(rewritten[:10000])

        # --- 2) Synthesize audio (HF TTS if chosen, otherwise gTTS fallback) ---
        with st.spinner("Synthesizing audio..."):
            audio_bytes = None
            if use_hf and HF_API_KEY:
                try:
                    audio_bytes = hf_tts(rewritten, model=tts_model)
                except Exception as e:
                    st.warning(f"Hugging Face TTS failed: {e}. Falling back to gTTS.")
            if audio_bytes is None:
                audio_bytes = gtts_synthesize(rewritten)

        st.audio(audio_bytes, format="audio/mp3")
        st.download_button("Download MP3", data=audio_bytes, file_name="echoverse.mp3", mime="audio/mpeg")

    except Exception as e:
        st.error(f"Error: {e}")
        st.write("If using Hugging Face, ensure HF_API_KEY in .env or uncheck 'Use Hugging Face' to demo locally.")
        # 2) Synthesize audio
        with st.spinner("Synthesizing audio..."):
            audio_bytes = None
            # Try Hugging Face TTS (may fail if model doesn't support audio)
            if use_hf and HF_API_KEY:
                try:
                    audio_bytes = hf_tts(rewritten, model=tts_model)
                except Exception as e:
                    st.warning(f"Hugging Face TTS failed: {e}. Falling back to gTTS.")
            # Fallback to gTTS
            if audio_bytes is None:
                audio_bytes = gtts_synthesize(rewritten)
        st.audio(audio_bytes, format="audio/mp3")
        st.download_button("Download MP3", data=audio_bytes, file_name="echoverse.mp3", mime="audio/mpeg")
    except Exception as e:
        st.error(f"Error during generation: {e}")
        st.write("Common fixes: ensure HF_API_KEY in .env, pick a smaller text-gen model (e.g., google/flan-t5-small), or uncheck 'Use Hugging Face' to demo locally.")