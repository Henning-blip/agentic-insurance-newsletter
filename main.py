import os
import logging
import requests
from dotenv import load_dotenv, find_dotenv
from anthropic import Anthropic
from logging.handlers import RotatingFileHandler

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger('main_logger')

handler = RotatingFileHandler(
    'app.log',
    maxBytes=1024*1024,
    backupCount=5,
    encoding='utf-8',
    delay=True
)
handler.setLevel(logging.INFO)
handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))  # Forcing formatter to ensure consistent format despite basicConfig

logger.addHandler(handler)

load_dotenv(find_dotenv())

ANTROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

logger.info(f"Environment variables loaded: ANTHROPIC_API_KEY found={ANTROPIC_API_KEY is not None}, TELEGRAM_BOT_TOKEN found={TELEGRAM_BOT_TOKEN is not None}")

client = Anthropic(api_key=ANTROPIC_API_KEY)

def rewrite_news_for_customers(professional_text: str) -> str:
    logger.info("Sending text for analysis to AI...")
    system_prompt = """You are an assistant for a insurance broker. 
    Summarize complex insurance news for private customers in 2-3 simple sentences. 
    Use emojis and a friendly tone."""

    try:
        logger.debug(f"Using AI model: {client.model}")
        response = client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=300,
            temperature=0.5,
            system=system_prompt,
            messages=[{"role": "user", "content": f"Summarize:\n\n{professional_text}"}]
        )
        return response.content[0].text
    except Exception as e:
        logger.error(f"Error in AI generation: {e}")
        return None

def send_to_telegram(message_text: str):
    if not message_text: 
        return
    logger.info("Sending to Telegram...")
    if not TELEGRAM_BOT_TOKEN:
        logger.error("Missing Telegram bot token!")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message_text, "parse_mode": "Markdown"}

    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        logger.info("Successfully sent to Telegram!")
    except Exception as e:
        logger.error(f"Telegram error: {e} (Status Code: {getattr(response, 'status_code', None)}, Response: {response.text})")

if __name__ == "__main__":
    dummy_text = """BGH-Ruling (Case IV ZR 123/25): Judges rule in favor of insurance policyholders in cases of gross negligence in building insurance.

    Key points:
    - Increased protection for private customers
    - Clarified responsibilities of insurers
    - Important for existing policies and new contracts"""
    if not all([ANTROPIC_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID]):
        logger.error("Missing API keys in .env!")
    else:
        output = rewrite_news_for_customers(dummy_text)
        send_to_telegram(output)