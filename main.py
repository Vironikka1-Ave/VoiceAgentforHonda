import os
import traceback
from openai import OpenAI
import speech_recognition as sr
import pdfplumber
from pydub import AudioSegment
from pydub.playback import play
from gtts import gTTS
from langdetect import detect

# Directly set your API key here
API_KEY = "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"  # <-- Replace with your actual key

if not API_KEY or not API_KEY.startswith("sk-"):
    print(" ERROR: Invalid API key. Please paste your correct OpenAI API key.")
    exit(1)

#  Initialize OpenAI client
client = OpenAI(api_key=API_KEY)

#  Load PDF Knowledge Base
def load_pdf(path):
    text = ""
    try:
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                p = page.extract_text()
                if p:
                    text += p + "\n"
    except Exception as e:
        print("load_pdf error:", e)
    return text

knowledge_base = load_pdf("Honda_knowledgeBase.pdf")
print(" Knowledge base loaded, length:", len(knowledge_base))

# Detect Language
def detect_language(text):
    try:
        lang = detect(text)
        print(f" Detected language: {lang}")
        return lang
    except:
        return "en"

#  Speak using OpenAI TTS or gTTS for Indian languages
def speak(text, lang="en"):
    try:
        if lang == "en":
            print(" Using OpenAI TTS for English...")
            res = client.audio.speech.create(model="gpt-4o-mini-tts", voice="alloy", input=text)
            audio = res.read()
            with open("reply.mp3", "wb") as f:
                f.write(audio)
            sound = AudioSegment.from_file("reply.mp3")
            play(sound)
        else:
            print(f" Using gTTS for language: {lang}")
            tts = gTTS(text=text, lang=lang)
            tts.save("reply.mp3")
            sound = AudioSegment.from_file("reply.mp3")
            play(sound)
        return True
    except Exception as e:
        print(" speak() exception:", e)
        traceback.print_exc()
        return False

# Listen using Microphone + Whisper
def listen():
    r = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            print(" Adjusting for ambient noise...")
            r.adjust_for_ambient_noise(source, duration=0.7)
            print(" Listening (timeout=6, phrase_time_limit=12)...")
            audio = r.listen(source, timeout=6, phrase_time_limit=12)
    except sr.WaitTimeoutError:
        print(" listen() timeout")
        return ""
    except Exception as e:
        print(" Microphone error:", e)
        traceback.print_exc()
        return ""

    try:
        with open("input.wav", "wb") as f:
            f.write(audio.get_wav_data())
        size = os.path.getsize("input.wav")
        if size < 500:
            print(" Recorded audio too small")
            return ""
        print(" Sending audio for transcription...")
        resp = client.audio.transcriptions.create(file=open("input.wav", "rb"), model="whisper-1")
        txt = getattr(resp, "text", None) or (resp.get("text") if isinstance(resp, dict) else "")
        print(" Transcription:", repr(txt))
        return txt or ""
    except Exception as e:
        print(" Transcription error:", e)
        traceback.print_exc()
        return ""

#  System Prompt
SYSTEM_PROMPT = f"""
You are a multilingual Honda Cars India customer support assistant.
Detect the user's language (English, Hindi, Tamil, Telugu, Marathi) and reply in the same language.
Use ONLY the provided Honda knowledge base.

Role: Friendly, knowledgeable, professional.
Traits: Empathetic, patient, proactive.
Tone: Warm, simple, natural voice style.

Knowledge Base:
{knowledge_base}
"""

#  GPT Query
def ask_gpt(user, history):
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
    msgs.extend(history)
    msgs.append({"role": "user", "content": user})
    try:
        print(" Sending to GPT:", repr(user)[:120])
        res = client.chat.completions.create(model="gpt-4o-mini", messages=msgs)
        out = res.choices[0].message.content
        print("GPT Response:", repr(out)[:300])
        return out or "Sorry, I couldn't generate a response."
    except Exception as e:
        print("ask_gpt error:", e)
        traceback.print_exc()
        return "Error."

# Main Loop
def main():
    speak("Hi there! Are you a first-time user? If yes, may I know your name?", lang="en")
    history = []
    while True:
        text = listen()
        if not text:
            continue
        if text.lower().strip() in ["exit", "stop", "quit", "bye"]:
            speak("Thank you for contacting Honda. Goodbye.", lang="en")
            break
        reply = ask_gpt(text, history)
        print("Bot:", reply)
        history.append({"role": "user", "content": text})
        history.append({"role": "assistant", "content": reply})
        lang = detect_language(reply)
        speak(reply, lang)

if __name__ == "__main__":
    main()