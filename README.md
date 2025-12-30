# සිංහල චැට්බොට් - Sinhala Chatbot

A voice-enabled Sinhala chatbot that uses speech recognition, AI chat, and text-to-speech capabilities.

## Features

- 🎤 **Voice Recording** - Record your voice in Sinhala
- 🔊 **Speech-to-Text** - Converts Sinhala speech to text using Whisper ASR (`seniruk/whisper-small-si`)
- 🤖 **AI Chat** - Get intelligent responses from Google Gemini AI
- 🔈 **Text-to-Speech** - Listen to responses in Sinhala using Google TTS
- 💬 **Conversation History** - Maintains context across messages

## Project Structure

```
chatbot-project-python/
├── app/
│   ├── main.py              # FastAPI backend
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css    # Styling
│   │   └── js/
│   │       └── script.js    # Frontend logic
│   └── templates/
│       └── index.html       # Main UI template
├── .env                     # Environment variables (create this)
├── .env.example             # Example environment file
├── requirements.txt         # Python dependencies
└── README.md               # This file
```

## Prerequisites

- Python 3.9 or higher
- A modern web browser (Chrome, Firefox, Edge)
- Microphone access
- Google Gemini API key

## Installation

### 1. Clone or navigate to the project

```bash
cd chatbot-project-python
```

### 2. Create a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the example environment file and add your API key:

```bash
# Windows
copy .env.example .env

# macOS/Linux
cp .env.example .env
```

Edit `.env` and add your Gemini API key:

```
GEMINI_API_KEY=your_actual_api_key_here
```

**Get your API key from:** [Google AI Studio](https://makersuite.google.com/app/apikey)

## Running the Application

### Start the server

```bash
# From the project root directory
cd app
python main.py
```

Or using uvicorn directly:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Access the application

Open your browser and navigate to:
```
http://localhost:8000
```

## Usage

1. **Click the microphone button** to start recording
2. **Speak in Sinhala** - say your question or message
3. **Click the pause button** to stop recording
4. Wait for the AI to process and respond
5. **Click the speaker button** to hear the response
6. **Click the trash icon** to clear conversation history

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Main chatbot interface |
| `/api/speech-to-text` | POST | Convert audio to text |
| `/api/chat` | POST | Send message to Gemini AI |
| `/api/text-to-speech` | POST | Convert text to audio |
| `/api/clear-history` | POST | Clear conversation history |
| `/api/health` | GET | Health check endpoint |

## Technical Details

### Speech-to-Text (ASR)
- Model: `seniruk/whisper-small-si` (Hugging Face)
- Optimized for Sinhala language
- Accepts WAV audio format at 16kHz

### AI Chat
- Model: Google Gemini 1.5 Flash
- Maintains conversation context
- Supports multi-turn conversations

### Text-to-Speech (TTS)
- Service: Google Text-to-Speech (gTTS)
- Language: Sinhala (si)
- Output: MP3 audio stream

## Troubleshooting

### Microphone not working
- Ensure browser has microphone permissions
- Check if microphone is properly connected
- Try refreshing the page

### ASR model loading slow
- First load downloads the model (~500MB)
- Subsequent loads use cached model
- Consider using GPU for faster inference

### Gemini API errors
- Verify API key is correct in `.env`
- Check API quota limits
- Ensure internet connectivity

### Audio playback issues
- Check browser audio permissions
- Verify speakers/headphones are connected
- Try a different browser

## Future Improvements

- [ ] Add support for multiple languages
- [ ] Implement real-time streaming transcription
- [ ] Add user authentication
- [ ] Deploy to cloud server
- [ ] Add voice activity detection
- [ ] Implement caching for faster responses

## License

This project is for educational purposes.

## Acknowledgments

- [Whisper ASR Model](https://huggingface.co/seniruk/whisper-small-si) by seniruk
- [Google Gemini AI](https://ai.google.dev/)
- [Google Text-to-Speech](https://gtts.readthedocs.io/)
