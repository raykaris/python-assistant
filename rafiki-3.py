import threading
import queue
import pyttsx3
import speech_recognition as sr
import webbrowser
import google.generativeai as genai
import os
from dotenv import load_dotenv
import winsound
import pywhatkit
import psutil
from datetime import datetime

# ---------------- TTS (thread-safe) ----------------
engine = pyttsx3.init()
speech_queue = queue.Queue()

def speech_loop():
    while True:
        text = speech_queue.get()
        if text is None:
            break
        print(f"Rafiki: {text}")  # ✅ Print what Rafiki is saying
        engine.say(text)
        engine.runAndWait()
        speech_queue.task_done()

threading.Thread(target=speech_loop, daemon=True).start()

def speak(text):
    speech_queue.put(text)

# ---------------- Gemini Setup ----------------
load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
model = genai.GenerativeModel("gemini-2.0-flash")

# ---------------- Skills ----------------
def process_command(command):
    command = command.lower()

    if "open youtube" in command:
        speak("Opening YouTube.")
        webbrowser.open("https://youtube.com")

    elif "play music" in command:
        song = command.replace("play music", "").strip()
        if song:
            speak(f"Playing {song} on YouTube.")
            pywhatkit.playonyt(song)
        else:
            speak("Playing some music on YouTube.")
            webbrowser.open("https://www.youtube.com/results?search_query=music")

    elif "stop music" in command or "close music" in command:
        speak("Stopping music.")
        for proc in psutil.process_iter(['pid', 'name']):
            if proc.info['name'] and proc.info['name'].lower() in ["chrome.exe", "msedge.exe", "firefox.exe"]:
                proc.kill()
                speak("Music stopped.")
                break
        else:
            speak("I didn’t find any browser playing music.")

    elif "open google" in command:
        speak("Opening Google.")
        webbrowser.open("https://google.com")

    elif "what time" in command or "what's the time" in command:
        now = datetime.now().strftime("%H:%M")
        speak(f"The time is {now}.")

    elif "what date" in command or "what's the date" in command:
        today = datetime.now().strftime("%A, %B %d, %Y")
        speak(f"Today is {today}.")

    else:
        try:
            response = model.generate_content(command)
            reply = response.text
            speak(reply)
        except Exception as e:
            speak("Sorry, I had an error.")

    # ✅ Done beep
    winsound.Beep(600, 150)

# ---------------- Wake Word Listener ----------------
def listen_for_wake_word():
    recognizer = sr.Recognizer()
    mic = sr.Microphone()
    with mic as source:
        recognizer.adjust_for_ambient_noise(source)

    while True:
        try:
            with mic as source:
                audio = recognizer.listen(source, phrase_time_limit=5)
            command = recognizer.recognize_google(audio).lower()

            if "hey rafiki" in command:
                # ✅ Wake beep
                winsound.Beep(1000, 200)

                speak("Yes, I'm listening...")

                with mic as source:
                    audio = recognizer.listen(source, phrase_time_limit=7)
                try:
                    user_command = recognizer.recognize_google(audio)
                    print(f"You: {user_command}")
                    process_command(user_command)
                except sr.UnknownValueError:
                    speak("Sorry, I didn’t catch that.")

        except sr.UnknownValueError:
            pass

# ---------------- Start Assistant ----------------
if __name__ == "__main__":
    speak("Rafiki voice assistant is now running. Say 'Hey Rafiki' to wake me up.")
    listen_for_wake_word()
