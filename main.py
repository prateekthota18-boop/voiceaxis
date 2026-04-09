import sys
import threading
import time
import os
import random

from intent import parse_intent
from actions import (
    speak as root_speak, listen as root_listen,
    open_youtube, click_first_video, click_by_title,
    send_email,
    web_search, click_first_result,
    open_app, close_tab, close_window, new_tab, go_back, minimize_window,
    open_spotify, play_spotify, play_pause, next_song, previous_song
)

from overlay import VoiceAxisOverlay
ov = VoiceAxisOverlay()

EXIT_PHRASES = ["exit", "quit", "goodbye", "stop", "bye", "go to sleep"]
CANCEL_PHRASES = ["over", "cancel", "nevermind"]

def speak(text):
    ov.set_state("speaking")
    ov.add_line(text)
    root_speak(text)
    ov.set_state("idle")

def listen():
    ov.set_state("listening")
    ov.add_line("...")
    text = root_listen()
    if text: ov.add_line(f"You: {text}")
    ov.set_state("idle")
    return text

def is_exit_command(text):
    return any(phrase in text.lower().strip() for phrase in EXIT_PHRASES)

def is_cancel_command(text):
    return any(phrase in text.lower().strip() for phrase in CANCEL_PHRASES)

def get_missing_info(prompt_text):
    speak(prompt_text)
    response = listen()
    if not response:
        speak("Hmm didn't catch that, say that again?")
        response = listen()
    if response and is_cancel_command(response):
        speak("No problem.")
        return None
    return response

def handle_action(intent):
    action = intent.get("action", "unknown")

    if action == "greet":
        speak(random.choice(["Hey! What do you need?", "Hi there!", "What's up?"]))
        return True

    # Group 1: YouTube
    elif action == "open_youtube":
        query = intent.get("query")
        if not query:
            query = get_missing_info("What should I search for on YouTube?")
            if not query: return True
        speak("Opening that up for you!")
        open_youtube(query)
        return True

    elif action == "click_by_title":
        title = intent.get("title", "")
        if title:
            # We skip an inner confirmation here to stay short and fast, but let's confirm the visual scan.
            # Only do the OCR without speaking again, because a filler phrase was already spoken.
            if click_by_title(title):
                speak("Found it!")
            else:
                speak("Hmm, I couldn't spot that on the screen.")
        return True

    # Group 2: Email
    elif action == "send_email":
        to = intent.get("to")
        if not to:
            to = get_missing_info("Who should I send this to?")
            if not to: return True
        
        subject = intent.get("subject")
        if not subject:
            subject = get_missing_info("What should the subject be?")
            if not subject: return True

        body = intent.get("body")
        if not body:
            body = get_missing_info("What should the message say?")
            if not body: return True

        if send_email(to, subject, body):
            speak("Done!")
        else:
            speak("Ah, something went wrong sending that.")
        return True

    # Group 3: Web Search
    elif action == "web_search":
        query = intent.get("query")
        if not query:
            query = get_missing_info("What should I look up?")
            if not query: return True
        speak("Looking that up now.")
        web_search(query)
        return True

    # Group 4: Apps
    elif action == "open_app":
        name = intent.get("name")
        if not name:
            name = get_missing_info("Which app should I open?")
            if not name: return True
        speak(f"Launching {name} now.")
        open_app(name)
        return True

    # Group 5: Spotify Specific Search
    elif action == "play_spotify":
        query = intent.get("query")
        if not query:
            query = get_missing_info("What song or artist do you want me to play?")
            if not query: return True
        speak("Nice choice! Playing it now.")
        play_spotify(query)
        return True

    # No-arg globals execution
    elif action in ["click_first_video", "click_first_result", "close_tab", "close_window", "new_tab", 
                   "go_back", "minimize_window", "open_spotify", "play_pause", "next_song", "previous_song"]:
        globals()[action]()
        return True

    elif action == "unknown":
        return False

    else:
        return False

def voice_assistant_loop():
    speak("Hey! What do you need?")
    while True:
        try:
            user_text = listen()
            if not user_text: continue
            
            if is_exit_command(user_text):
                speak("Catch you later!")
                ov.stop()
                time.sleep(1)
                break
                
            if is_cancel_command(user_text):
                speak(random.choice(["No problem.", "Sure thing.", "Yep!"]))
                continue

            filler = random.choice(["Got it!", "Sure thing!", "On it!", "Yep!", "Done!", "There you go!"])
            speak(filler)

            ov.add_line("...") # Clean presentation representing Groq API logic execution internally
            intent = parse_intent(user_text)
            
            handled = handle_action(intent)
            if not handled:
                speak("Hmm didn't catch that, say that again?")

        except KeyboardInterrupt:
            speak("Catch you later!")
            ov.stop()
            time.sleep(1)
            break
        except Exception as e:
            print(f"[Loop Exception] {e}")
            speak("Whoops, something went wrong.")
            time.sleep(1)

    os._exit(0)

if __name__ == "__main__":
    t = threading.Thread(target=ov.start, daemon=True)
    t.start()
    time.sleep(1)
    voice_assistant_loop()
