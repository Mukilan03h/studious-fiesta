# Local Model Setup Guide

This guide helps you set up the chatbot with local models instead of cloud services.

## Prerequisites

### 1. Install Ollama
Download and install Ollama from: https://ollama.ai/

After installation, run:
```bash
ollama serve
```

Then pull the Gemma2 model:
```bash
ollama pull gemma2
```

### 2. Install Dependencies
```bash
pip install -e .
```

### 3. GPU Support (Optional but Recommended)
For faster processing, especially for Whisper:

**Windows with NVIDIA GPU:**
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

**Mac with Apple Silicon:**
```bash
# PyTorch for Mac comes with MPS support by default
```

Then update your `.env`:
```
WHISPER_DEVICE=cuda  # or "mps" for Mac
```

## Model Options

### Whisper STT Models
- `tiny` - Fastest, least accurate (~1GB RAM)
- `base` - Good balance (~1GB RAM) **[Default]**
- `small` - Better accuracy (~2GB RAM)
- `medium` - High accuracy (~5GB RAM)
- `large` - Best accuracy (~10GB RAM)

### Ollama Models
You can use any model available in Ollama:
```bash
ollama pull gemma2        # Default
ollama pull llama3.2      # Alternative
ollama pull mistral       # Alternative
```

Update `.env` with your chosen model:
```
OLLAMA_MODEL=llama3.2
```

### Piper TTS Voices
Available voices: https://github.com/rhasspy/piper/blob/master/VOICES.md

Examples:
- `en_US-lessac-medium` (Default)
- `en_US-amy-medium`
- `en_GB-alan-medium`

## Configuration

Copy `env.example` to `.env`:
```bash
cp env.example .env
```

Edit `.env` with your settings:
```bash
# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=gemma2

# Whisper Configuration
WHISPER_MODEL=base
WHISPER_DEVICE=cpu  # Change to "cuda" or "mps" if you have GPU

# Piper TTS
PIPER_VOICE=en_US-lessac-medium

# Twilio (required)
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
```

## Running the Bot

1. Make sure Ollama is running:
```bash
ollama serve
```

2. Start the bot:
```bash
python server.py
```

## Performance Tips

1. **Use GPU**: Set `WHISPER_DEVICE=cuda` (NVIDIA) or `WHISPER_DEVICE=mps` (Apple Silicon)
2. **Choose smaller models**: Start with `WHISPER_MODEL=base` and `OLLAMA_MODEL=gemma2`
3. **Monitor resources**: Use `nvidia-smi` (NVIDIA) or Activity Monitor (Mac) to check GPU/RAM usage
4. **Upgrade if needed**: If response is slow, consider:
   - Upgrading to `WHISPER_MODEL=small`
   - Using a smaller Ollama model like `gemma2:2b`

## Troubleshooting

### Ollama Connection Error
- Ensure Ollama is running: `ollama serve`
- Check if port 11434 is available
- Verify model is downloaded: `ollama list`

### Whisper Out of Memory
- Use a smaller model: `WHISPER_MODEL=tiny` or `base`
- Use CPU: `WHISPER_DEVICE=cpu`

### Slow Response Times
- Enable GPU acceleration
- Use smaller models
- Ensure no other heavy processes are running

## Benefits of Local Models

✅ **Privacy**: All data stays on your machine
✅ **Cost**: No API fees
✅ **Offline**: Works without internet (after initial model download)
✅ **Customization**: Full control over models
✅ **No Rate Limits**: Process as much as your hardware allows
