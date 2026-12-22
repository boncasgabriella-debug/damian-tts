import edge_tts
from fastapi import FastAPI, Query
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

class SpeakRequest(BaseModel):
    text: str
    rate: str = "+5%"
    pitch: str = "-6Hz"

def normalize_param(val: str) -> str:
    val = val.strip()
    if not val.startswith(("+", "-")):
        return "+" + val
    return val

async def generate_audio_bytes(text: str, rate: str, pitch: str) -> bytes:
    communicate = edge_tts.Communicate(
        text=text,
        voice="hu-HU-TamasNeural",
        rate=normalize_param(rate),
        pitch=normalize_param(pitch),
    )
    chunks = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            chunks.extend(chunk["data"])
    return bytes(chunks)

@app.get("/")
def health():
    return {"status": "Damian TTS online", "voice": "hu-HU-TamasNeural"}

@app.get("/speak")
async def speak_get(
    text: str = Query("Átnéztem a holnapi terved. Túl sok feladatot raktál délelőttre szünet nélkül. Áttegyem a megbeszélést délutánra?"),
    rate: str = "+5%",
    pitch: str = "-6Hz",
):
    audio = await generate_audio_bytes(text, rate, pitch)
    return Response(content=audio, media_type="audio/mpeg")

@app.post("/speak")
async def speak_post(req: SpeakRequest):
    audio = await generate_audio_bytes(req.text, req.rate, req.pitch)
    return Response(content=audio, media_type="audio/mpeg")
