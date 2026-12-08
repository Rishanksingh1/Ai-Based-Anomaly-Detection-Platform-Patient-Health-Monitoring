"""Optional e-mail alerts. Configure with environment variables (never hard-code secrets):

    SMTP_USER, SMTP_PASSWORD (Gmail app password), ALERT_TO,
    SMTP_HOST (default smtp.gmail.com), SMTP_PORT (default 587)
"""
import os
import smtplib
from email.message import EmailMessage


def send_alert(patient_id, vitals, result):
    """Send an alert e-mail. Returns True on success, False if not configured/failed."""
    user, password, to = os.getenv("SMTP_USER"), os.getenv("SMTP_PASSWORD"), os.getenv("ALERT_TO")
    if not (user and password and to):
        return False
    msg = EmailMessage()
    msg["Subject"] = f"[{result['severity'].upper()}] Health alert - Patient {patient_id}"
    msg["From"], msg["To"] = user, to
    msg.set_content(
        f"Patient {patient_id}\nReasons: {', '.join(result['reasons'])}\n"
        f"Vitals: {vitals}\n\nAutomated demo alert - not a medical device."
    )
    try:
        with smtplib.SMTP(os.getenv("SMTP_HOST", "smtp.gmail.com"), int(os.getenv("SMTP_PORT", 587)), timeout=15) as s:
            s.starttls()
            s.login(user, password)
            s.send_message(msg)
        return True
    except Exception as e:
        print("Email alert failed:", e)
        return False
