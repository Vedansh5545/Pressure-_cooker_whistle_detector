import time
import threading
import requests
import numpy as np
import sounddevice as sd
import pyttsx3

# ==== CONFIG ====
BOT_TOKEN = "8426826181:AAE0ZqRmLtTwer2678SKD2DJ0dV_g900LVI"
CHAT_ID = "8456632474"   # your chat id
WHISTLES_TARGET = 3

SAMPLE_RATE = 16000           # 16 kHz
CHUNK_DURATION = 0.5          # seconds per audio chunk
AMPLITUDE_THRESHOLD = 0.25    # tweak this for your room
MIN_GAP_BETWEEN_WHISTLES = 3.0  # seconds between whistles

# ==== TTS SETUP ====
tts_engine = pyttsx3.init()

def speak(text: str):
    try:
        tts_engine.say(text)
        tts_engine.runAndWait()
    except Exception as e:
        print("TTS error:", e)

# ==== TELEGRAM SENDER ====
def send_telegram_message(text: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {"chat_id": CHAT_ID, "text": text}
    try:
        r = requests.post(url, data=data, timeout=5)
        print("Telegram status:", r.status_code, r.text)
    except Exception as e:
        print("Error sending Telegram message:", e)

# ==== MAIN WHISTLE DETECTOR ====
def listen_for_whistles():
    print("Starting whistle detector...")
    print("Listening for pressure cooker whistles...")
    print("Test mode: type 'Whistle' (case-insensitive) in this terminal to simulate a whistle.\n")

    whistles_count = 0
    last_whistle_time = 0.0
    lock = threading.Lock()

    def trigger_whistle(source: str, rms: float | None = None):
        nonlocal whistles_count, last_whistle_time

        with lock:
            now = time.time()
            # enforce spacing only for audio; for text we let user spam if they want
            if source == "AUDIO" and (now - last_whistle_time) <= MIN_GAP_BETWEEN_WHISTLES:
                return

            whistles_count += 1
            last_whistle_time = now

            rms_str = f", RMS={rms:.3f}" if rms is not None else ""
            print(f"[{source}] Whistle detected! Count={whistles_count}{rms_str}")

            if whistles_count >= WHISTLES_TARGET:
                msg = (
                    f"🫧 Whistle blown detected (pun intended)! "
                    f"The cooker has whistled {whistles_count} times.\n"
                    f"Better check it before your curry turns into charcoal 😅"
                )
                print("Sending alert:", msg)
                send_telegram_message(msg)

                # 🔊 TTS ALERT
                speak(
                    "Warning! Whistle blown detected, pun intended. "
                    "Your pressure cooker has whistled three times. "
                    "Better check the food before it burns."
                )

                whistles_count = 0  # reset after alert

    # ---- Audio callback ----
    def audio_callback(indata, frames, time_info, status):
        if status:
            print("Status:", status)

        audio = indata[:, 0]  # mono
        rms = float(np.sqrt(np.mean(audio ** 2)))
        # print(f"RMS={rms:.3f}")  # uncomment to see live RMS values

        if rms > AMPLITUDE_THRESHOLD:
            trigger_whistle("AUDIO", rms)

    # ---- Text input thread (type 'Whistle' to simulate) ----
    def text_input_loop():
        while True:
            try:
                user_in = input().strip()
            except EOFError:
                break

            if user_in.lower() == "whistle":
                trigger_whistle("TEXT")
            elif user_in:
                print("Tip: type 'Whistle' to simulate a whistle event.")

    threading.Thread(target=text_input_loop, daemon=True).start()

    # ---- Start audio stream ----
    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        callback=audio_callback,
        blocksize=int(SAMPLE_RATE * CHUNK_DURATION)
    ):
        try:
            while True:
                time.sleep(0.1)
        except KeyboardInterrupt:
            print("Stopping detector.")

if __name__ == "__main__":
    listen_for_whistles()
