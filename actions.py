import os
import time
import queue
import smtplib
import tempfile
import threading
import webbrowser
import urllib.parse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import numpy as np
import sounddevice as sd
import scipy.io.wavfile as wav
import speech_recognition as sr
import pyautogui
import pytesseract

from elevenlabs.client import ElevenLabs
import pygame

from config import GROQ_API_KEY, GMAIL_ADDRESS, GMAIL_APP_PASSWORD, CONTACTS

try:
    from config import ELEVENLABS_API_KEY
except ImportError:
    ELEVENLABS_API_KEY = ""

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Audio Constants
stop_speaking_event = threading.Event()
SAMPLE_RATE = 16000
BLOCK_SIZE = 1600
ENERGY_THRESHOLD = 400
SILENCE_TIMEOUT = 1.5
WAIT_FOR_SPEECH = 8
MAX_DURATION = 15

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
pygame.mixer.init()

# ElevenLabs client
el_client = None
if ELEVENLABS_API_KEY:
    el_client = ElevenLabs(api_key=ELEVENLABS_API_KEY)


def speak(text):
    """Speak text using ElevenLabs block generation into Pygame, with interruption support."""
    print(f"[VoiceAxis] {text}")
    if not el_client:
        print("[Warning] No ELEVENLABS_API_KEY set in config.py. Please add it to hear audio.")
        return

    safe_text = text.replace('"', "'")
    unique_id = int(time.time() * 1000)
    temp_path = os.path.join(tempfile.gettempdir(), f"voiceaxis_tts_{unique_id}.mp3")

    try:
        from elevenlabs import ElevenLabs
        client = ElevenLabs(api_key=ELEVENLABS_API_KEY)
        audio = client.text_to_speech.convert(
            voice_id="JBFqnCBsd6RMkjVDRZzb",
            text=safe_text,
            model_id="eleven_turbo_v2_5"
        )
        with open(temp_path, "wb") as f:
            for chunk in audio:
                if chunk:
                    f.write(chunk)
    except Exception as e:
        print(f"[Speaker Error] {e}")
        return

    def _monitor_interruption():
        threshold = ENERGY_THRESHOLD * 2.5
        def callback(indata, frames, time_info, status):
            rms = np.sqrt(np.mean(indata.astype(np.float32) ** 2))
            if rms > threshold:
                stop_speaking_event.set()
        try:
            with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16", blocksize=BLOCK_SIZE, callback=callback):
                while pygame.mixer.music.get_busy() and not stop_speaking_event.is_set():
                    time.sleep(0.05)
        except Exception:
            pass

    stop_speaking_event.clear()
    pygame.mixer.music.load(temp_path)
    pygame.mixer.music.play()

    threading.Thread(target=_monitor_interruption, daemon=True).start()

    while pygame.mixer.music.get_busy():
        if stop_speaking_event.is_set():
            pygame.mixer.music.stop()
            print("[VoiceAxis] Interrupted by user.")
            break
        time.sleep(0.05)

    pygame.mixer.music.unload()
    try:
        os.remove(temp_path)
    except:
        pass

def listen():
    """Wait for user speech and transcribe until silence."""
    audio_q = queue.Queue()
    def _audio_callback(indata, frames, time_info, status):
        audio_q.put(indata.copy())

    all_chunks = []
    speech_started = False
    silence_start = None
    record_start = time.time()

    print("[Listening...] Speak now.")
    try:
        with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16",
                            blocksize=BLOCK_SIZE, callback=_audio_callback):
            while True:
                try:
                    chunk = audio_q.get(timeout=0.5)
                except queue.Empty:
                    continue
                all_chunks.append(chunk)
                elapsed = time.time() - record_start
                rms = np.sqrt(np.mean(chunk.astype(np.float32) ** 2))

                if rms > ENERGY_THRESHOLD:
                    speech_started = True
                    silence_start = None
                elif speech_started:
                    if silence_start is None:
                        silence_start = time.time()
                    elif time.time() - silence_start >= SILENCE_TIMEOUT:
                        print("[Silence detected, processing...]")
                        break

                if not speech_started and elapsed >= WAIT_FOR_SPEECH:
                    print("[Listen] No speech detected (timeout).")
                    return None
                if elapsed >= MAX_DURATION:
                    print("[Listen] Max recording time reached.")
                    break

        if not speech_started or not all_chunks:
            return None

        audio_data = np.concatenate(all_chunks)
        temp_path = os.path.join(tempfile.gettempdir(), "voiceaxis_temp.wav")
        wav.write(temp_path, SAMPLE_RATE, audio_data)

        recognizer = sr.Recognizer()
        with sr.AudioFile(temp_path) as source:
            audio = recognizer.record(source)

        text = recognizer.recognize_google(audio)
        print(f"[You said] {text}")
        return text

    except sr.UnknownValueError:
        print("[Listen] Could not understand audio.")
        return None
    except Exception as e:
        print(f"[Listen] Error: {e}")
        return None


# ──────────────────────────────────────────────
# 1. YOUTUBE
# ──────────────────────────────────────────────
def open_youtube(query):
    encoded = urllib.parse.quote_plus(query)
    webbrowser.open(f"https://www.youtube.com/results?search_query={encoded}")
    return True

def click_first_video():
    pyautogui.click(640, 380)
    return True

def click_by_title(partial_title):
    try:
        screenshot = pyautogui.screenshot()
        data = pytesseract.image_to_data(screenshot, output_type=pytesseract.Output.DICT)
        target = partial_title.lower()
        best_match_idx = -1
        for i, text in enumerate(data['text']):
            if text.strip() and (target in text.lower() or text.lower() in target):
                if len(text.strip()) > 3:
                    best_match_idx = i
                    break
        if best_match_idx != -1:
            x = data['left'][best_match_idx] + data['width'][best_match_idx] // 2
            y = data['top'][best_match_idx] + data['height'][best_match_idx] // 2
            pyautogui.click(x, y)
            return True
        return False
    except Exception as e:
        print(f"[OCR Error] {e}")
        return False

# ──────────────────────────────────────────────
# 2. GMAIL
# ──────────────────────────────────────────────
def resolve_contact(name):
    if not name: return None
    text = name.strip().lower()
    if "@" in text: return text
    for contact_name, email in CONTACTS.items():
        if contact_name.lower() in text or text in contact_name.lower():
            return email
    return None

def send_email(to, subject, body):
    recipient = resolve_contact(to)
    if not recipient: return False
    try:
        msg = MIMEMultipart()
        msg["From"] = GMAIL_ADDRESS
        msg["To"] = recipient
        msg["Subject"] = subject if subject else "Message from VoiceAxis"
        msg.attach(MIMEText(body, "plain"))
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"[Email Error] {e}")
        return False

# ──────────────────────────────────────────────
# 3. GOOGLE SEARCH
# ──────────────────────────────────────────────
def web_search(query):
    encoded = urllib.parse.quote_plus(query)
    webbrowser.open(f"https://www.google.com/search?q={encoded}")
    return True

def click_first_result():
    pyautogui.click(640, 350)
    return True

# ──────────────────────────────────────────────
# 4. APPS AND TABS
# ──────────────────────────────────────────────
def open_app(name):
    apps = {
        'notepad': 'notepad.exe',
        'calculator': 'calc.exe',
        'word': 'winword.exe',
        'excel': 'excel.exe',
        'file explorer': 'explorer.exe'
    }
    target = apps.get(name.lower().strip(), name.lower().strip())
    try:
        os.startfile(target)
        return True
    except:
        return False

def close_tab(): pyautogui.hotkey('ctrl', 'w'); return True
def close_window(): pyautogui.hotkey('alt', 'f4'); return True
def new_tab(): pyautogui.hotkey('ctrl', 't'); return True
def go_back(): pyautogui.hotkey('alt', 'left'); return True
def minimize_window(): pyautogui.hotkey('win', 'down'); return True

# ──────────────────────────────────────────────
# 5. SPOTIFY
# ──────────────────────────────────────────────
def open_spotify():
    try:
        os.startfile("spotify.exe")
    except:
        webbrowser.open("https://open.spotify.com")
    return True

def play_spotify(query):
    encoded = urllib.parse.quote_plus(query)
    webbrowser.open(f"https://open.spotify.com/search/{encoded}")
    return True

def play_pause(): pyautogui.press('playpause'); return True
def next_song(): pyautogui.press('nexttrack'); return True
def previous_song(): pyautogui.press('prevtrack'); return True
