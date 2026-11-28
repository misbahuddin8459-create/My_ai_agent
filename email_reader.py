import imaplib
import email
from email.header import decode_header
import time
import requests
import subprocess
import json
import os
from dotenv import load_dotenv

load_dotenv()
# --- CONFIGURATION ---
EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_APP_PASSWORD = os.getenv("EMAIL_APP_PASSWORD")
IMAP_SERVER = "imap.gmail.com"

# Validation Keywords
NO_REPLY_TERMS = ["noreply", "no-reply", "donotreply", "newsletter", "marketing", "support", "info@", "updates@"]
JOB_KEYWORDS = ["job", "offer", "interview", "hiring", "application", "career", "recruiter", "opportunity"]

# Memory Trackers
highest_known_uid = 0
is_first_run = True
processed_uids = set()

def get_system_time():
    """Returns the current system time."""
    return time.strftime("%Y-%m-%d %H:%M:%S")

def run_cmd_command(command):
    """Executes a terminal command and returns the output."""
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=10)
        return result.stdout if result.stdout else "Command executed successfully (no output)."
    except Exception as e:
        return f"Error executing command: {e}"

# A dictionary to map the tool names Qwen outputs to your actual Python functions
AVAILABLE_TOOLS = {
    "get_system_time": get_system_time,
    "run_cmd_command": run_cmd_command
}

# --- 2. DEFINE THE TOOL SCHEMA FOR QWEN ---
# This tells the model exactly what tools exist and what arguments they need.
QWEN_TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "get_system_time",
            "description": "Get the current real-time clock from the Windows system.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_cmd_command",
            "description": "Execute a terminal/CMD command on the local Windows machine.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "The exact CMD command to run (e.g., 'dir', 'ping google.com')"
                    }
                },
                "required": ["command"]
            }
        }
    }
] 

def get_email_body(msg):
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            content_disposition = str(part.get("Content-Disposition"))
            if content_type == "text/plain" and "attachment" not in content_disposition:
                return part.get_payload(decode=True).decode(errors="ignore")
    else:
        return msg.get_payload(decode=True).decode(errors="ignore")
    return ""

def check_and_reply_emails():
    global is_first_run, highest_known_uid, processed_uids
    
    try:
        mail = imaplib.IMAP4_SSL(IMAP_SERVER)
        mail.login(EMAIL_ADDRESS, EMAIL_APP_PASSWORD)
        mail.select("inbox")

        if is_first_run:
            status, messages = mail.uid('search', None, "ALL")
            if status == "OK" and messages[0]:
                uid_list = messages[0].split()
                highest_known_uid = int(uid_list[-1])
            print(f"[{time.strftime('%X')}] Startup complete. Baseline set at UID {highest_known_uid}.")
            is_first_run = False
            mail.logout()
            return

        search_criteria = f"(UNSEEN UID {highest_known_uid + 1}:*)"
        status, messages = mail.uid('search', None, search_criteria)
        
        if status != "OK" or not messages[0]:
            mail.logout()
            return 
            
        new_uids = messages[0].split()

        for uid_bytes in new_uids:
            uid = int(uid_bytes)
            
            if uid in processed_uids:
                continue
                
            res, msg_data = mail.uid('fetch', uid_bytes, "(RFC822)")
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    
                    mail.uid('store', uid_bytes, '+FLAGS', '(\\Seen)')
                    
                    subject_raw = msg.get("Subject", "No Subject")
                    subject, encoding = decode_header(subject_raw)[0]
                    if isinstance(subject, bytes):
                        subject = subject.decode(encoding if encoding else "utf-8")
                        
                    sender = msg.get("From", "").lower()
                    body = get_email_body(msg).lower()
                    
                    is_company = any(term in sender for term in NO_REPLY_TERMS)
                    is_job_offer = any(word in subject.lower() or word in body for word in JOB_KEYWORDS)

                    if is_company and not is_job_offer:
                        # Update trackers for skipped spam
                        processed_uids.add(uid)
                        if uid > highest_known_uid:
                            highest_known_uid = uid
                        continue
                        
                    if is_job_offer:
                        print(f"\n🚨 [JOB ALERT!] Potential job/interview email from {sender}!")

                    print(f"\n[{time.strftime('%X')}] New message detected!")
                    print(f"---> Asking Qwen to process: {sender}")

                    # 1. First Call: Send the prompt AND the tools schema
                    messages_history = [
                        {"role": "system", "content": "You are Misba, the personal AI assistant for Misbahuddin. You have access to local system tools. Use them if necessary to answer the user's email request."},
                        {"role": "user", "content": f"Please reply to this email: {get_email_body(msg)}"}
                    ]

                    try:
                        # Notice we use the /api/chat endpoint now, not /api/generate
                        ollama_res = requests.post("http://127.0.0.1:11434/api/chat", json={
                            "model": "qwen2.5:3b",
                            "messages": messages_history,
                            "tools": QWEN_TOOLS_SCHEMA,
                            "stream": False,
                            "keep_alive": -1  # Keeps model in VRAM for instant replies
                        }, timeout=30)

                        response_data = ollama_res.json()
                        ai_message = response_data.get("message", {})

                        # 2. Check if Qwen wants to use a tool
                        if "tool_calls" in ai_message:
                            print(f"[DEBUG] Qwen requested a tool call: {ai_message['tool_calls']}")

                            # Add Qwen's tool request to the history
                            messages_history.append(ai_message)

                            # Execute every tool Qwen asked for
                            for tool_call in ai_message["tool_calls"]:
                                function_name = tool_call["function"]["name"]
                                arguments = tool_call["function"].get("arguments", {})
                                if isinstance(arguments, str):
                                    arguments = json.loads(arguments) if arguments else {}

                                print(f"⚙️ Executing local tool: {function_name}({arguments})")

                                # Run the actual Python function
                                if function_name in AVAILABLE_TOOLS:
                                    # ** arguments unpacks the dictionary into function arguments
                                    tool_result = AVAILABLE_TOOLS[function_name](**arguments)
                                else:
                                    tool_result = f"Error: Tool {function_name} not found."

                                # Add the tool's output back to the chat history
                                messages_history.append({
                                    "role": "tool",
                                    "content": str(tool_result),
                                    "name": function_name
                                })

                            # 3. Second Call: Send the tool results back to Qwen for the final answer
                            print("[DEBUG] Sending tool results back to Qwen...")
                            final_res = requests.post("http://127.0.0.1:11434/api/chat", json={
                                "model": "qwen2.5:3b",
                                "messages": messages_history,
                                "stream": False,
                                "keep_alive": -1
                            }, timeout=30)

                            ai_text = final_res.json().get("message", {}).get("content", "").strip()

                        else:
                            # Qwen just answered normally without using tools
                            ai_text = ai_message.get("content", "").strip()

                        mail_agent_res = requests.post("http://localhost:3001/send-email", json={
                            "to_email": sender,
                            "subject": f"Re: {subject}",
                            "body": ai_text
                        }, timeout=15)

                        if mail_agent_res.status_code == 200:
                            print(f"---> SUCCESS! Replied to {sender}\n")
                            processed_uids.add(uid)
                            if uid > highest_known_uid:
                                highest_known_uid = uid
                        else:
                            print(f"[ERROR] Mail Agent failed: {mail_agent_res.text}\n")

                    except Exception as e:
                        print(f"[ERROR] Failed to contact Ollama or Mail Agent: {e}\n")

        mail.close()
        mail.logout()

    except Exception as e:
        print(f"[ERROR] IMAP connection failed: {e}")

if __name__ == "__main__":
    print("Misba: Email Reader is online with post-reply tracking...")
    while True:
        check_and_reply_emails()
        time.sleep(15)
