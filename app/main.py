import os
import io
import tempfile
from pathlib import Path
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import google.generativeai as genai
from gtts import gTTS
import torch
import soundfile as sf
import numpy as np
from scipy import signal

# Load environment variables
load_dotenv()

# Global variables for ASR model
asr_model = None
model_loaded = False
model_loading = False

# Conversation history storage (in-memory for local use)
conversation_history = []

# Configure Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# Local model path (relative to project root)
LOCAL_MODEL_PATH = Path(__file__).resolve().parent.parent / "final_model"

# Fallback Hugging Face ASR Model
HUGGINGFACE_MODEL_ID = "seniruk/whisper-small-si"


def load_asr_model():
    """Load the ASR model - tries local model first, falls back to Hugging Face"""
    global asr_model, model_loaded, model_loading
    
    if model_loaded:
        return asr_model
    
    model_loading = True
    
    from transformers import WhisperProcessor, WhisperForConditionalGeneration
    
    processor = None
    model = None
    model_source = None
    
    # Try loading from local path first
    if LOCAL_MODEL_PATH.exists():
        print("=" * 50)
        print(f"Loading ASR model from local path: {LOCAL_MODEL_PATH}")
        print("=" * 50)
        try:
            processor = WhisperProcessor.from_pretrained(str(LOCAL_MODEL_PATH))
            model = WhisperForConditionalGeneration.from_pretrained(str(LOCAL_MODEL_PATH), torch_dtype=torch.float32)
            model_source = "local"
            print("✓ Local model loaded successfully!")
        except Exception as e:
            print(f"⚠ Failed to load local model: {str(e)}")
            print("Falling back to Hugging Face model...")
            processor = None
            model = None
    else:
        print(f"⚠ Local model not found at: {LOCAL_MODEL_PATH}")
        print("Falling back to Hugging Face model...")
    
    # Fall back to Hugging Face if local model failed
    if model is None:
        print("=" * 50)
        print(f"Loading ASR model from Hugging Face: {HUGGINGFACE_MODEL_ID}")
        print("This may take a minute on first run...")
        print("=" * 50)
        processor = WhisperProcessor.from_pretrained(HUGGINGFACE_MODEL_ID)
        model = WhisperForConditionalGeneration.from_pretrained(HUGGINGFACE_MODEL_ID, torch_dtype=torch.float32)
        model_source = "huggingface"
        print("✓ Hugging Face model loaded successfully!")
    
    # Optimize for inference
    model.eval()
    
    device = "cpu"
    if torch.cuda.is_available():
        device = "cuda"
        model = model.half()  # Use float16 on GPU
        model = model.to("cuda")
        print("✓ Using GPU with float16 for faster inference")
    else:
        print("ℹ Running on CPU")
    
    asr_model = {
        "processor": processor,
        "model": model,
        "device": device,
        "source": model_source
    }
    
    model_loaded = True
    model_loading = False
    print(f"✓ Model ready! (Source: {model_source})")
    return asr_model


def transcribe_audio(audio_path: str) -> str:
    """Transcribe audio file to text - optimized"""
    global asr_model
    
    processor = asr_model["processor"]
    model = asr_model["model"]
    device = asr_model["device"]
    
    # Fast audio loading with soundfile (faster than librosa)
    audio_array, sample_rate = sf.read(audio_path)
    
    # Convert stereo to mono if needed
    if len(audio_array.shape) > 1:
        audio_array = audio_array.mean(axis=1)
    
    # Resample to 16kHz if needed (Whisper requirement)
    if sample_rate != 16000:
        num_samples = int(len(audio_array) * 16000 / sample_rate)
        audio_array = signal.resample(audio_array, num_samples)
    
    # Ensure float32
    audio_array = audio_array.astype(np.float32)
    
    # Process input
    inputs = processor(audio_array, sampling_rate=16000, return_tensors="pt").input_features
    
    if device == "cuda":
        inputs = inputs.half().to("cuda")
    
    # Generate with optimized parameters for speed
    with torch.no_grad():
        predicted_ids = model.generate(
            inputs,
            max_length=225,           # Shorter max length
            num_beams=1,              # Greedy decoding (fastest)
            do_sample=False,
            use_cache=True
        )
    
    return processor.batch_decode(predicted_ids, skip_special_tokens=True)[0].strip()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load model at startup"""
    print("\n🚀 Starting Sinhala Chatbot Server...")
    load_asr_model()
    print("✓ Server ready!\n")
    yield
    print("\n👋 Shutting down...")


# Initialize FastAPI app with lifespan (preload model)
app = FastAPI(title="Sinhala Chatbot", version="1.0.0", lifespan=lifespan)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files and templates
BASE_DIR = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.get("/")
async def home(request: Request):
    """Render the main chatbot interface"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/model-status")
async def get_model_status():
    """Check if ASR model is loaded"""
    source = asr_model.get("source", None) if asr_model else None
    return JSONResponse({"loaded": model_loaded, "loading": model_loading, "source": source})


@app.post("/api/speech-to-text")
async def speech_to_text(audio: UploadFile = File(...)):
    """Convert speech to text using Whisper ASR model"""
    if not model_loaded:
        raise HTTPException(status_code=503, detail="Model still loading...")
    
    try:
        audio_bytes = await audio.read()
        
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
            tmp_file.write(audio_bytes)
            tmp_path = tmp_file.name
        
        try:
            transcription = transcribe_audio(tmp_path)
            return JSONResponse({"success": True, "text": transcription})
        finally:
            os.unlink(tmp_path)
            
    except Exception as e:
        print(f"ASR Error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Speech recognition failed: {str(e)}")


@app.post("/api/chat")
async def chat(request: Request):
    """
    Send text to Gemini API and get response
    """
    global conversation_history
    
    try:
        data = await request.json()
        user_message = data.get("message", "")
        
        if not user_message:
            raise HTTPException(status_code=400, detail="Message is required")
        
        if not GEMINI_API_KEY:
            raise HTTPException(
                status_code=500, 
                detail="GEMINI_API_KEY not configured. Please set it in .env file"
            )
        
        # Add user message to history
        conversation_history.append({
            "role": "user",
            "parts": [user_message]
        })
        
        # Create Gemini model
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        # Build conversation context
        chat = model.start_chat(history=conversation_history[:-1])
        
        # Send message and get response
        response = chat.send_message(user_message)
        assistant_message = response.text
        
        # Add assistant response to history
        conversation_history.append({
            "role": "model",
            "parts": [assistant_message]
        })
        
        # Keep only last 20 messages to prevent memory issues
        if len(conversation_history) > 20:
            conversation_history = conversation_history[-20:]
        
        return JSONResponse({
            "success": True,
            "response": assistant_message
        })
        
    except Exception as e:
        print(f"Chat Error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Chat failed: {str(e)}")


@app.post("/api/text-to-speech")
async def text_to_speech(request: Request):
    """
    Convert text to speech using Google TTS
    """
    try:
        data = await request.json()
        text = data.get("text", "")
        lang = data.get("lang", "si")  # Default to Sinhala
        
        if not text:
            raise HTTPException(status_code=400, detail="Text is required")
        
        # Generate speech
        tts = gTTS(text=text, lang=lang, slow=False)
        
        # Save to bytes buffer
        audio_buffer = io.BytesIO()
        tts.write_to_fp(audio_buffer)
        audio_buffer.seek(0)
        
        return StreamingResponse(
            audio_buffer,
            media_type="audio/mpeg",
            headers={"Content-Disposition": "inline; filename=speech.mp3"}
        )
        
    except Exception as e:
        print(f"TTS Error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Text-to-speech failed: {str(e)}")


@app.post("/api/clear-history")
async def clear_history():
    """Clear conversation history"""
    global conversation_history
    conversation_history = []
    return JSONResponse({"success": True, "message": "Conversation history cleared"})


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return JSONResponse({
        "status": "healthy",
        "gemini_configured": GEMINI_API_KEY is not None
    })


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
