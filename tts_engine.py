import os
import wave
import requests
import soundfile as sf
import sounddevice as sd
from piper import PiperVoice

# High-quality English voice model URLs
MODEL_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/lessac/medium/en_US-lessac-medium.onnx"
CONFIG_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json"
MODEL_FILE = "en_US-lessac-medium.onnx"
CONFIG_FILE = "en_US-lessac-medium.onnx.json"
OUTPUT_FILE = "output.wav"

def download_file(url, filename):
    """Downloads the voice model files if they are not already in the folder."""
    if not os.path.exists(filename):
        print(f"Downloading {filename} (this only happens once)...")
        response = requests.get(url, stream=True)
        with open(filename, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        print(f"Successfully downloaded {filename}")

def speak(text):
    """Converts text to speech and plays it directly."""
    # 1. Check for offline files, download if missing
    download_file(MODEL_URL, MODEL_FILE)
    download_file(CONFIG_URL, CONFIG_FILE)

    # 2. Load the voice engine
    print("Loading voice...")
    voice = PiperVoice.load(MODEL_FILE)

    # 3. Synthesize the text into a WAV audio file
    print("Generating speech...")
    with wave.open(OUTPUT_FILE, "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)

    # 4. Play the audio directly through your Windows 11 audio output
    print("Playing audio...")
    data, sample_rate = sf.read(OUTPUT_FILE)
    sd.play(data, sample_rate)
    sd.wait() # Keeps the script running until the sentence finishes
    print("Finished speaking.\n")

if __name__ == "__main__":
    # Test the pipeline
    test_message = "Hello! I am your local AI agent. My voice is running entirely offline."
    speak(test_message)
