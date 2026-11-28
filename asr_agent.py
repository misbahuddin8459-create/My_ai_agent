import torch
import nemo.collections.asr as nemo_asr
import subprocess
import os

# --- 1. SETUP & LOAD MODEL ---
def init_asr_model():
    print("Loading AI4Bharat Hindi IndicConformer into VRAM... (This takes a moment)")
    # This automatically downloads the 120M parameter Hindi model from HuggingFace
    model = nemo_asr.models.ASRModel.from_pretrained("ai4bharat/indicconformer_stt_hi_hybrid_ctc_rnnt_large")
    
    # Push to your Asus TUF GPU
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.freeze() # Lock weights for inference
    model = model.to(device)
    
    # Activate the highly accurate RNN-T decoder
    model.cur_decoder = "rnnt" 
    print("✅ Model loaded and ready!")
    return model

# --- 2. AUDIO PREPARATION ---
def prep_audio(input_file):
    """Converts WhatsApp OGG/PTT to 16kHz Mono WAV (Required by model)"""
    output_file = "ready_for_asr.wav"
    # Ensure you have ffmpeg installed and added to your Windows PATH
    subprocess.run(["ffmpeg", "-y", "-i", input_file, "-ac", "1", "-ar", "16000", output_file], 
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return output_file

# --- 3. TRANSCRIPTION FUNCTION ---
def transcribe_hindi(model, audio_path):
    print(f"Processing audio: {audio_path}")
    ready_audio = prep_audio(audio_path)
    
    # Run the model
    # language_id='hi' triggers the Hindi-specific pathways
    transcript = model.transcribe([ready_audio], batch_size=1, language_id='hi')[0]
    
    # Clean up the temporary converted file
    if os.path.exists(ready_audio):
        os.remove(ready_audio)
        
    return transcript

# --- TEST IT ---
if __name__ == "__main__":
    # 1. Load it once when the script starts
    hindi_asr = init_asr_model()
    
    # 2. Test it on an audio file
    test_file = "your_whatsapp_voice_note.ogg" 
    
    if os.path.exists(test_file):
        result = transcribe_hindi(hindi_asr, test_file)
        print(f"\n🗣️ Transcription:\n{result}")
    else:
        print(f"Please place a file named {test_file} in this folder to test.")
