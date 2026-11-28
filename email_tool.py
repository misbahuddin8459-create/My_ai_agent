import smtplib
from email.message import EmailMessage
import os
from dotenv import load_dotenv

load_dotenv()


def send_email(target_email, subject, body):
    # REPLACE THESE WITH YOUR DETAILS
    my_email =os.getenv("EMAIL_ADDRESS")
    app_password =os.getenv("EMAIL_APP_PASSWORD")

    msg = EmailMessage()
    msg.set_content(body)
    msg['Subject'] = subject
    msg['From'] = my_email
    msg['To'] = target_email

    print(f"Connecting to email server to send to {target_email}...")
    try:
        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login(my_email, app_password)
        server.send_message(msg)
        server.quit()
        print("✅ Email sent successfully!")
        return "I have successfully sent the email."
    except Exception as e:
        print(f"❌ Failed to send email: {e}")
        return "I encountered an error while trying to send the email."
