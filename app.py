import base64
import io
import os
import re
import wave
import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

MODEL = "gemini-2.5-flash-preview-tts"
DEFAULT_VOICE = "Charon"

class SpeakRequest(BaseModel):
    text: str
    voice: str = DEFAULT_VOICE

def pcm_to_wav(pcm_data: bytes, sample_rate: int = 24000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_data)
    return buf.getvalue()

async def generate_gemini_audio(text: str, voice: str) -> bytes:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="Hianyzik a GEMINI_API_KEY a Vercel beallitasokbol.")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={api_key}"
    prompt = f"Read aloud the following Hungarian transcript in a calm, natural, confident tone:\n{text}"
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {
                        "voiceName": voice
                    }
                }
            }
        }
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(url, json=payload)

    if resp.status_code != 200:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)

    data = resp.json()
    parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    inline = next((p.get("inlineData") for p in parts if "inlineData" in p), None)

    if not inline or "data" not in inline:
        raise HTTPException(status_code=500, detail="Nem erkezett hangadat a Geminitol.")

    pcm_bytes = base64.b64decode(inline["data"])
    mime = inline.get("mimeType", "")
    rate_match = re.search(r"rate=(\d+)", mime)
    sample_rate = int(rate_match.group(1)) if rate_match else 24000

    return pcm_to_wav(pcm_bytes, sample_rate)

@app.get("/")
def health():
    return {"status": "Damian Gemini TTS online", "default_voice": DEFAULT_VOICE}

@app.get("/speak")
async def speak_get(
    text: str = Query("Átnéztem a holnapi terved. Túl sok feladatot raktál délelőttre szünet nélkül. Áttegyem a megbeszélést délutánra?"),
    voice: str = DEFAULT_VOICE,
):
    audio = await generate_gemini_audio(text, voice)
    return Response(content=audio, media_type="audio/wav")

@app.post("/speak")
async def speak_post(req: SpeakRequest):
    audio = await generate_gemini_audio(req.text, req.voice)
    return Response(content=audio, media_type="audio/wav")
