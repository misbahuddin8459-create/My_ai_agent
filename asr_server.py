import os
import time
import subprocess
import torch
import nemo.collections.asr as nemo_asr
import uvicorn
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import PlainTextResponse

app = FastAPI(title="Misba Hindi ASR Engine")

print(f"[{time.strftime('%X')}] Loading AI4Bharat IndicConformer into VRAM...")
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model = nemo_asr.models.ASRModel.restore_from("indicconformer_stt_hi_hybrid_rnnt_large.nemo")
model.freeze()
model = model.to(device)
model.cur_decoder = "rnnt" 
print(f"[{time.strftime('%X')}] ✅ Hindi Voice Engine Ready on Port 3002!")

def prep_audio(input_file):
    """Converts incoming audio to 16kHz Mono WAV"""
    output_file = f"temp_{int(time.time())}.wav"
    # Ensure FFmpeg is installed and added to your Windows PATH variables
    subprocess.run(["ffmpeg", "-y", "-i", input_file, "-ac", "1", "-ar", "16000", output_file], 
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return output_file

@app.post("/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    temp_input = f"raw_{file.filename}"
    with open(temp_input, "wb") as f:
        f.write(await file.read())
        
    print(f"[{time.strftime('%X')}] Received audio. Converting and transcribing...")
    
    ready_audio = prep_audio(temp_input)
    
    # Run transcription
    raw_result = model.transcribe([ready_audio], batch_size=1, language_id='hi')
    
    # Safely extract the raw string whether NeMo returns a tuple or a list
    if isinstance(raw_result, tuple):
        transcript = raw_result[0][0]
    elif isinstance(raw_result, list):
        transcript = raw_result[0]
    else:
        transcript = str(raw_result)
        
    # Clean up local files
    if os.path.exists(temp_input): os.remove(temp_input)
    if os.path.exists(ready_audio): os.remove(ready_audio)
        
    print(f"[{time.strftime('%X')}] 🗣️ Result: {transcript}")
    
    # Return plain text so the Voice Agent receives a clean string
    return PlainTextResponse(transcript)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=3002)