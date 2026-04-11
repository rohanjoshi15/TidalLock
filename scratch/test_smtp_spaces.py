
import asyncio
import aiosmtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os
from dotenv import load_dotenv

load_dotenv()

async def test_smtp_spaces():
    user = os.getenv("GMAIL_USER")
    password = os.getenv("GMAIL_APP_PASSWORD")
    to = " rohan.joshi1155@gmail.com " # LEADING/TRAILING SPACES
    
    msg = MIMEMultipart()
    msg["From"] = user
    msg["To"] = to
    msg["Subject"] = "Test with spaces"
    msg.attach(MIMEText("Test body"))
    
    print(f"Testing SMTP with recipient: '{to}'")
    try:
        await aiosmtplib.send(
            msg,
            hostname="smtp.gmail.com",
            port=587,
            username=user.strip(),
            password=password.strip(),
            start_tls=True,
        )
        print("Success!")
    except Exception as e:
        print(f"Failed as expected or unexpected: {e}")

if __name__ == "__main__":
    asyncio.run(test_smtp_spaces())
