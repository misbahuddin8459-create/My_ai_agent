import os
import requests
import speech_recognition as sr
from duckduckgo_search import DDGS

# Assuming these are your local files
from tts_engine import speak  
# from email_tool import send_email 
# from email_reader import get_unread_emails 

def get_hindi_text(audio_file_path):
    url = "http://127.0.0.1:3002/transcribe"
    with open(audio_file_path, "rb") as file_data:
        package = {"file": (audio_file_path, file_data, "audio/wav")}
        try:
            response = requests.post(url, files=package)
            return response.text
        except Exception as e:
            return f"Error connecting to ASR: {e}"

def listen_and_transcribe():
    recognizer = sr.Recognizer()
    sr.pause_threshold = 2.0  
    sr.dynamic_energy_threshold = True 
    
    with sr.Microphone() as source:
        print("\nAdjusting for background noise... please wait.")
        recognizer.adjust_for_ambient_noise(source, duration=1)
        print("🟢 Listening! Speak now... (stop talking to finish)")
        
        try:
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=15)
            with open("temp_mic.wav", "wb") as f:
                f.write(audio.get_wav_data())
        except sr.WaitTimeoutError:
            return ""
            
    print("Transcribing via Local ASR...")
    text = get_hindi_text("temp_mic.wav")
    print(f"🗣️ You said: {text.strip()}")
    return text.strip()

if __name__ == "__main__":
    print("\n--- AI Agent is Ready ---")
    
    chat_history = [
            {"role": "system", "content": "You are Misba, a witty, helpful AI voice assistant. ALWAYS reply in the exact same language the user uses. If the user speaks Hindi, you MUST reply in Hinglish (Hindi written in the English alphabet, e.g., 'Haan, main kar dungi'). NEVER use Devanagari script. Do not guess phone numbers. When you use a tool, naturally tell the user what you did in 1 or 2 normal sentences."}
        ]

    # 1. ACTUAL PYTHON FUNCTIONS (THE ACTIONS)
    def get_weather(city):
        print(f"\n🛠️ [ACTION] Checking weather for {city}...")
        try:
            headers = {'User-Agent': 'curl/7.68.0'}
            return requests.get(f"https://wttr.in/{city}?format=3", headers=headers, timeout=5).text
        except:
            return "Could not fetch the weather."

    def search_web(query):
        print(f"\n🔍 [ACTION] Searching the web for: {query}...")
        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            results = DDGS(headers=headers).text(query, max_results=2)
            if not results: return "No results found."
            return "\n".join([f"{r['title']}: {r['body']}" for r in results])
        except Exception as e:
            return "Web search failed."

    def open_application(app_name):
        print(f"\n💻 [ACTION] Opening application: {app_name}...")
        try:
            clean_name = app_name.lower().strip()
            # Handle Windows command names
            app_map = {
                "whatsapp": "whatsapp:",
                "spotify": "spotify:",
                "calculator": "calc",
                "file explorer": "explorer",
                "settings": "ms-settings:",
                "notepad": "notepad"
            }
            target = app_map.get(clean_name, clean_name)
            os.system(f"start {target}")
            return f"Successfully opened {app_name}."
        except Exception as e:
            return f"Failed to open {app_name}."

    # 2. JSON SCHEMA (TEACHES LLAMA WHAT IT CAN DO)
    tools_list = [
        {
            "type": "function",
            "function": {
                "name": "get_weather",
                "description": "Check the current weather for a specific city.",
                "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}
            }
        },
        {
            "type": "function",
            "function": {
                "name": "search_web",
                "description": "Search the live internet for recent news, facts, or any information you do not already know.",
                "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "The search term"}}, "required": ["query"]}
            }
        },
        {
            "type": "function",
            "function": {
                "name": "open_application",
                "description": "Open a software application or program on the computer (like Notepad, Calculator, Spotify, etc).",
                "parameters": {
                    "type": "object", 
                    "properties": {
                        "app_name": {"type": "string", "description": "The name of the application to open"}
                    }, 
                    "required": ["app_name"]
                }
            }
        },
        {
                "type": "function",
                "function": {
                    "name": "send_whatsapp",
                    "description": "Send a WhatsApp message to a phone number.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "number": {
                                "type": "string", 
                                "description": "The recipient's phone number (e.g. 919876543210). IF THE USER ONLY GIVES A NAME, LEAVE THIS EMPTY. NEVER guess or make up a random number."
                            },
                            "message": {"type": "string", "description": "The text message content to send"}
                        },
                        "required": ["message"]
                    }
                }
            }
    ]

    while True:
        user_text = listen_and_transcribe()
        if not user_text:
            continue

        chat_history.append({"role": "user", "content": user_text})
        if len(chat_history) > 11:
            chat_history.pop(1)

        try:
            print("Thinking...")
            response = requests.post(
                "http://localhost:11434/api/chat",
                json={
                    "model": "qwen2.5:3b",
                    "messages": chat_history,
                    "tools": tools_list,
                    "stream": False,
                },
            ).json()

            message = response.get("message", {})

            if "tool_calls" in message:
                chat_history.append(message)

                for tool in message["tool_calls"]:
                    func_name = tool["function"]["name"]
                    args = tool["function"]["arguments"]

                    if func_name == "get_weather":
                        result = get_weather(args.get("city", ""))
                    elif func_name == "search_web":
                        result = search_web(args.get("query", ""))
                    elif func_name == "open_application":
                        result = open_application(args.get("app_name", ""))
                    elif func_name == "send_whatsapp":
                        target_num = args.get("number", "").strip()
                        msg_body = args.get("message", "")
                        
                        if not target_num:
                            print("Misba: What is the recipient's phone number?")
                            speak("What is the recipient's phone number?")
                            raw_num = input("Enter number with country code (e.g., 919876543210): ")
                            target_num = raw_num.strip().replace("+", "").replace(" ", "").replace("-", "")
                        else:
                            target_num = target_num.replace("+", "").replace(" ", "").replace("-", "")

                        try:
                            res = requests.post(
                                "http://localhost:3000/send-whatsapp",
                                json={"number": target_num, "text": msg_body},
                                timeout=10,
                            )
                            if res.status_code == 200:
                                result = "WhatsApp message sent successfully."
                            else:
                                result = f"Failed to send. Error: {res.text}"
                        except Exception:
                            result = "Could not reach the WhatsApp bridge on port 3000."

                    chat_history.append({"role": "tool", "content": result})

                # Get final response from AI after tools
                final_response = requests.post(
                    "http://localhost:11434/api/chat",
                    json={
                        "model": "qwen2.5:3b",
                        "messages": chat_history,
                        "stream": False,
                    },
                ).json()

                ai_reply = final_response.get("message", {}).get("content", "")
            else:
                ai_reply = message.get("content", "")

            chat_history.append({"role": "assistant", "content": ai_reply})
            print(f"Misba: {ai_reply}")
            speak(ai_reply)

        except Exception as e:
            print("Could not reach Ollama.", e)
