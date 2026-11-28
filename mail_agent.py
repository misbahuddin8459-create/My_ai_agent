from flask import Flask, request, jsonify
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# --- CONFIGURATION ---
# Replace with your actual Gmail address and Google App Password
SENDER_EMAIL =os.getenv("EMAIL_ADDRESS")
APP_PASSWORD =os.getenv("EMAIL_APP_PASSWORD")

@app.route('/send-email', methods=['POST'])
def send_email():
    data = request.json
    target_email = data.get("to_email")
    subject = data.get("subject", "Message from Misba AI")
    body = data.get("body")

    if not target_email or not body:
        return jsonify({"error": "Missing to_email or body parameters"}), 400

    try:
        msg = MIMEMultipart()
        msg['From'] = SENDER_EMAIL
        msg['To'] = target_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        # Connect to Gmail SMTP server
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.send_message(msg)
        server.quit()

        print(f"Success: Email sent to {target_email}")
        return jsonify({"success": True, "message": "Email sent."}), 200

    except Exception as e:
        print(f"Error sending email: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Start the server on port 3001
    app.run(port=3001)
