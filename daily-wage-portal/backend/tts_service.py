import hashlib
import os
from pathlib import Path
import edge_tts

AUDIO_CACHE_DIR = Path(__file__).resolve().parent.parent / "audio_cache"
AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)

VOICE_MAP = {
    "hi": "hi-IN-SwaraNeural",       # Hindi
    "en": "en-IN-NeerjaNeural",      # Indian English
    "kn": "kn-IN-SapnaNeural",       # Kannada
    "te": "te-IN-ShrutiNeural",      # Telugu
    "ta": "ta-IN-PallaviNeural",     # Tamil
    "mr": "mr-IN-AarohiNeural",      # Marathi
    "bn": "bn-IN-TanishaaNeural"     # Bengali
}

async def generate_speech_audio(text: str, lang: str = "hi") -> Path:
    """
    Generates MP3 audio for given text and language, using cached file if available.
    """
    if not text or not text.strip():
        text = "कोई जानकारी उपलब्ध नहीं है।"
        
    voice = VOICE_MAP.get(lang, "hi-IN-SwaraNeural")
    cache_key = hashlib.md5(f"{voice}:{text.strip()}".encode("utf-8")).hexdigest()
    output_path = AUDIO_CACHE_DIR / f"{cache_key}.mp3"

    if output_path.exists() and output_path.stat().st_size > 0:
        return output_path

    try:
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(output_path))
        return output_path
    except Exception as e:
        print(f"Error generating TTS with {voice}: {e}")
        # Fallback to Hindi or English if regional failed
        if voice != "hi-IN-SwaraNeural":
            try:
                communicate = edge_tts.Communicate(text, "hi-IN-SwaraNeural")
                await communicate.save(str(output_path))
                return output_path
            except Exception as e2:
                print(f"Fallback TTS error: {e2}")
        raise e
