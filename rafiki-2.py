import tkinter as tk
from tkinter import Canvas, Scrollbar
import threading, os, subprocess, datetime, webbrowser, random
import speech_recognition as sr
import pyjokes
import pyttsx3
import google.generativeai as genai
from dotenv import load_dotenv

# ---------------- CONFIG ----------------
WAKE_WORDS = ["hey rafiki", "rafiki"]

# Gemini setup
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
GEMINI_MODEL = "gemini-2.0-flash"
# ----------------------------------------

recognizer = sr.Recognizer()
tts = pyttsx3.init()
tts.setProperty("rate", 160)

# ---------------- SYSTEM SKILLS ----------------
class SkillManager:
    def __init__(self, speak_fn):
        self.skills = {}
        self.speak = speak_fn

    def register(self, trigger, action):
        """trigger can be a keyword or phrase."""
        self.skills[trigger.lower()] = action

    def try_execute(self, text):
        """Check if input matches a skill. Return True if executed."""
        for trigger, action in self.skills.items():
            if trigger in text.lower():
                action(text)
                return True
        return False


# ---------- Example Skills ----------
def skill_time(text):
    now = datetime.datetime.now().strftime("%H:%M")
    tts.say(f"The time is {now}")
    tts.runAndWait()

def skill_date(text):
    today = datetime.date.today().strftime("%A, %B %d, %Y")
    tts.say(f"Today is {today}")
    tts.runAndWait()

def skill_calculator(text):
    tts.say("Opening calculator")
    tts.runAndWait()
    if os.name == "nt":
        subprocess.Popen("calc.exe")
    else:
        subprocess.Popen(["gnome-calculator"])

def skill_notepad(text):
    tts.say("Opening notepad")
    tts.runAndWait()
    if os.name == "nt":
        subprocess.Popen("notepad.exe")
    else:
        subprocess.Popen(["gedit"])

def skill_music(text):
    """Play a song on YouTube"""
    song = text.lower().replace("play", "").strip()
    if song:
        tts.say(f"Playing {song} on YouTube")
        tts.runAndWait()
        webbrowser.open(f"https://www.youtube.com/results?search_query={song}")
    else:
        tts.say("Which song did you want me to play?")
        tts.runAndWait()

def skill_google(text):
    query = text.lower().replace("search google for", "").strip()
    if query:
        tts.say(f"Searching Google for {query}")
        tts.runAndWait()
        webbrowser.open(f"https://www.google.com/search?q={query}")
    else:
        tts.say("What do you want me to search?")
        tts.runAndWait()

def skill_joke(text):
    """Tell a random joke"""
    """
    jokes = [
        "Why don’t skeletons fight each other? Because they don’t have the guts.",
        "Why did the computer go to the doctor? Because it caught a bad virus.",
        "What do you call fake spaghetti? An impasta!",
        "Why did the scarecrow win an award? Because he was outstanding in his field."
    ]
    """
    # joke = random.choice(jokes)
    joke = pyjokes.get_joke()
    tts.say(joke)
    tts.runAndWait()
# ------------------------------------


class ChatGUI(tk.Frame):
    def __init__(self, root):
        super().__init__(root)
        self.root = root
        self.root.title("Rafiki Assistant with Skills")
        self.root.geometry("600x550")
        self.pack(fill="both", expand=True)

        # Chat display
        self.canvas = Canvas(self, bg="#f0f0f0")
        self.scrollbar = Scrollbar(self, command=self.canvas.yview)
        self.chat_frame = tk.Frame(self.canvas, bg="#f0f0f0")
        self.chat_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.chat_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Controls
        self.controls = tk.Frame(self)
        self.controls.pack(fill="x", pady=5)
        self.start_btn = tk.Button(self.controls, text="Start Assistant", command=self.start_assistant)
        self.start_btn.pack(side="left", padx=5)
        self.stop_btn = tk.Button(self.controls, text="Stop Assistant", command=self.stop_assistant, state="disabled")
        self.stop_btn.pack(side="left", padx=5)

        # Input row
        self.input_frame = tk.Frame(self)
        self.input_frame.pack(fill="x", pady=5)
        self.entry = tk.Entry(self.input_frame, font=("Arial", 12))
        self.entry.pack(side="left", fill="x", expand=True, padx=5)
        self.entry.bind("<Return>", lambda e: self.process_text_input())
        self.send_btn = tk.Button(self.input_frame, text="Send", command=self.process_text_input)
        self.send_btn.pack(side="right", padx=5)

        # Conversation history
        self.history = []

        # Register skills
        self.skill_manager = SkillManager(self.speak)
        self.skill_manager.register("time", skill_time)
        self.skill_manager.register("date", skill_date)
        self.skill_manager.register("open calculator", skill_calculator)
        self.skill_manager.register("open notepad", skill_notepad)
        self.skill_manager.register("play", skill_music)
        self.skill_manager.register("search google for", skill_google)
        self.skill_manager.register("tell me a joke", skill_joke)

        self.running = False
        self.thread = None

    def add_message(self, sender, message):
        frame = tk.Frame(self.chat_frame, bg="#f0f0f0", pady=5)
        if sender == "User":
            bubble = tk.Label(frame, text=message, bg="#cce5ff", padx=10, pady=5,
                              wraplength=400, anchor="e", justify="right")
            bubble.pack(anchor="e", padx=10)
        else:
            bubble = tk.Label(frame, text=message, bg="#d4edda", padx=10, pady=5,
                              wraplength=400, anchor="w", justify="left")
            bubble.pack(anchor="w", padx=10)
        frame.pack(fill="x", anchor="w", pady=2)
        self.canvas.update_idletasks()
        self.canvas.yview_moveto(1.0)

    def speak(self, text):
        self.add_message("Assistant", text)
        tts.say(text)
        tts.runAndWait()

    def listen(self):
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            try:
                audio = recognizer.listen(source, timeout=3, phrase_time_limit=5)
                text = recognizer.recognize_google(audio)
                self.add_message("User", text)
                return text
            except:
                return ""

    def gemini_reply(self, user_input: str) -> str:
        self.history.append({"role": "user", "parts": [user_input]})
        chat = genai.GenerativeModel(GEMINI_MODEL).start_chat(history=self.history)
        response = chat.send_message(user_input)
        assistant_message = response.text
        self.history.append({"role": "model", "parts": [assistant_message]})
        return assistant_message

    def handle_user_message(self, message: str):
        if not self.skill_manager.try_execute(message):
            reply = self.gemini_reply(message)
            self.speak(reply)

    def assistant_loop(self):
        self.speak("Rafiki has started. Say 'Hey Assistant' to wake me.")
        while self.running:
            text = self.listen()
            if not text:
                continue
            woke = any(w.lower() in text.lower() for w in WAKE_WORDS)
            if not woke:
                continue
            for w in WAKE_WORDS:
                if text.lower().startswith(w):
                    text = text[len(w):].strip()
            if not text:
                self.speak("Yes?")
                text = self.listen()
                if not text:
                    continue
            self.handle_user_message(text)

        self.running = False
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")

    def start_assistant(self):
        if not self.running:
            self.running = True
            self.start_btn.config(state="disabled")
            self.stop_btn.config(state="normal")
            self.thread = threading.Thread(target=self.assistant_loop, daemon=True)
            self.thread.start()

    def stop_assistant(self):
        self.running = False
        self.speak("Stopping rafiki.")

    def process_text_input(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, tk.END)
        self.add_message("User", text)
        self.handle_user_message(text)


if __name__ == "__main__":
    root = tk.Tk()
    app = ChatGUI(root)
    root.mainloop()
