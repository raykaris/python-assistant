import speech_recognition as sr
import pyttsx3
import webbrowser
import datetime
import time
import requests
import pywhatkit
import pyjokes

# WAKE_WORDS = ["hi rafiki", "rafiki"]

# initialize recognizer and TTS engine
recognizer = sr.Recognizer()
tts = pyttsx3.init()
tts.setProperty("rate", 160) # speaking rate

def speak(text: str):
    print("Rafiki:", text)
    tts.say(text)
    tts.runAndWait()

def listen(timeout: float = 5, phrase_time_limit: float = 7) -> str:
    # listen from microphone
    with sr.Microphone() as source:
        print("Listening...")
        try:
           audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
           text = recognizer.recognize_google(audio)
           print("Heard:", text)
           return text.lower()
        except sr.WaitTimeoutError:
            return ""
        except sr.UnknownValueError:
            return ""
        except sr.RequestError as e:
            print("Speech recognition request failed:", e)
            return ""
        
def run_rafiki():
    command = listen()
    if 'play' in command:
        song = command.replace('play', '')
        speak('playing' + song)
        pywhatkit.playonyt(song)
    elif 'time' in command:
        time = datetime.datetime.now().strftime('%H:%M:%S')
        print(time)
        speak('The time is' + time)
    elif 'joke' in command:
        speak(pyjokes.get_joke())
    elif 'hello' in command:
        speak('hello, how are you doing?')
    elif 'doing good' in command:
        speak('that is good to hear. Would you like me to play you some music? or search something for you on the internet?')
    elif 'not doing good' in command:
        speak('So sorry you feel that way. I can play some music to al teast boost your mood. Would you want me to do that?')
    elif 'stop' in command:
        speak('Goodbye')
        return False
    else:
        speak('sorry, I did not understand you. Please pardon')

while True:
    run_rafiki()