import speech_recognition as sr
import webbrowser
import pyttsx3
import time
import random
import musicLibrary
from difflib import SequenceMatcher
from openai import OpenAI

# ---------------- CONFIG ----------------

OPENAI_API_KEY = ""   # optional (leave empty if not using OpenAI)

client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

WAKE_WORDS = ["jarvis", "hey jarvis", "hi jarvis"]

IGNORE_WORDS = [
    "ok", "okay", "good", "fine", "alright",
    "hmm", "acha", "theek", "haan", "han"
]

# ---------------- UTILS ----------------

def similarity(a, b):
    return SequenceMatcher(None, a, b).ratio()

def fuzzy_match(command, keywords, threshold=0.6):
    for key in keywords:
        if similarity(command, key) > threshold:
            return True
    return False

def detect_language(text):
    hindi_chars = "हकमतनरलसािीुू"
    return "hi" if any(c in hindi_chars for c in text) else "en"

# ---------------- OFFLINE AI ----------------

offline_knowledge = {
    "who are you": "I am Jarvis, your personal assistant",
    "who made you": "Nisha created me using Python",
    "how are you": "I am doing great",
    "what is python": "Python is a popular programming language"
}

def offline_ai(command, lang):

    for key in offline_knowledge:
        if key in command:
            return offline_knowledge[key]

    if "samajh" in command or "samaj" in command:
        return "Main seekh rahi hoon Nisha" if lang=="hi" else "I am still learning Nisha"

    return random.choice([
        "I am still learning",
        "Can you say that differently?",
        "I am not sure yet"
    ])

# ---------------- SMART FALLBACK ----------------

SMART_FALLBACK = {

    "en": [
        "Hmm, I didn’t get that",
        "Can you rephrase it?",
        "Say it a bit differently"
    ],

    "hi": [
        "Thoda clear bolo",
        "Samajh nahi aaya",
        "Main seekh rahi hoon"
    ]

}

def smart_fallback(lang):
    return random.choice(SMART_FALLBACK[lang])

# ---------------- FEEDBACK ----------------

feedback_mode = False
last_command = ""

def save_feedback(command, feedback):

    try:
        with open("feedback.txt", "a") as f:
            f.write(f"{command} --> {feedback}\n")
    except:
        pass

# ---------------- VOICE ----------------

recognizer = sr.Recognizer()

engine = pyttsx3.init()
engine.setProperty("rate", 170)

# better voice
voices = engine.getProperty('voices')
engine.setProperty('voice', voices[0].id)

def speak(text):

    print("Jarvis:", text)

    engine.say(text)
    engine.runAndWait()

    time.sleep(0.3)

def listen():

    try:

        with sr.Microphone() as source:

            audio = recognizer.listen(
                source,
                timeout=5,
                phrase_time_limit=5
            )

        command = recognizer.recognize_google(audio)

        print("You said:", command)

        return command.lower()

    except sr.WaitTimeoutError:
        return ""

    except sr.UnknownValueError:
        return ""

    except Exception as e:
        print("Error:", e)
        return ""

# ---------------- MAIN ----------------

jarvis_active = False

context = {"last_action": None}

speak("Initializing Jarvis")

# adjust noise
try:
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=1)
except:
    print("Mic adjustment failed")

while True:

    command = listen()

    if not command:
        continue

    if command.strip() in IGNORE_WORDS:
        continue

    lang = detect_language(command)

    # ---------- FEEDBACK MODE ----------

    if feedback_mode:

        if fuzzy_match(command, ["yes", "haan", "correct", "right"]):

            speak("Glad I helped 😊" if lang=="en" else "Khushi hui madad karke 😊")

            save_feedback(last_command, "positive")

        else:

            speak("Thanks, I will improve" if lang=="en" else "Feedback ke liye shukriya")

            save_feedback(last_command, "negative")

        feedback_mode = False

        continue

    # ---------- WAKE WORD ----------

    if not jarvis_active:

        if any(w in command for w in WAKE_WORDS):

            jarvis_active = True

            speak("Yes Nisha, I am listening")

        continue

    # ---------- SLEEP ----------

    if fuzzy_match(command, ["sleep", "go to sleep", "so jao"]):

        speak("Going to sleep")

        jarvis_active = False

        continue

    # ---------- EXIT ----------

    if fuzzy_match(command, [
        "exit", "quit", "close",
        "close jarvis", "band karo",
        "stop jarvis"
    ]):

        speak("Goodbye Nisha ❤️")

        break

    # ---------- OFFLINE KNOWLEDGE ----------

    if any(key in command for key in offline_knowledge):

        speak(offline_ai(command, lang))

        continue

    # ---------- GOOGLE ----------

    if "google" in command:

        speak("Opening Google")

        webbrowser.open("https://www.google.com")

        context["last_action"] = "google"

    # ---------- YOUTUBE ----------

    elif "youtube" in command:

        speak("Opening YouTube")

        webbrowser.open("https://www.youtube.com")

        context["last_action"] = "youtube"

    # ---------- MUSIC ----------

    elif "play" in command:

        found = False

        for song in musicLibrary.music:

            if song in command:

                speak(f"Playing {song}")

                webbrowser.open(musicLibrary.music[song])

                context["last_action"] = "music"

                found = True

                break

        if not found:
            speak("Song not found")

    # ---------- ASK AI ----------

    elif command.startswith("ask"):

        question = command.replace("ask", "").strip()

        speak("Thinking...")

        try:

            if client:

                response = client.chat.completions.create(

                    model="gpt-4o-mini",

                    messages=[
                        {"role": "user", "content": question}
                    ]

                )

                answer = response.choices[0].message.content

                speak(answer)

            else:

                speak(offline_ai(question, lang))

        except Exception as e:

            print("AI Error:", e)

            speak(offline_ai(question, lang))

        speak("Was this helpful?")

        feedback_mode = True

        last_command = command

    # ---------- FALLBACK ----------

    else:

        speak(smart_fallback(lang))
