import os
import tempfile
import threading
import subprocess
import json

import pyttsx3
def WhisperModel(*args, **kwargs):
    from faster_whisper import WhisperModel as Model
    return Model(*args, **kwargs)


# ==================================================
# VOICE CONFIGURATION
# ==================================================

WHISPER_MODEL = "base.en"
VOICE_SPEED = 165
VOICE_VOLUME = 1.0

_whisper = None
_model_lock = threading.Lock()
_voice_lock = threading.Lock()


# ==================================================
# SPEECH TO TEXT
# ==================================================

def get_whisper():

    global _whisper

    with _model_lock:

        if _whisper is None:

            _whisper = WhisperModel(
                WHISPER_MODEL,
                device="cpu",
                compute_type="int8"
            )

    return _whisper




def listen(audio_bytes):

    from pathlib import Path
    import subprocess

    if not audio_bytes:
        raise ValueError("No audio was recorded.")

    root = Path(__file__).resolve().parent

    executable = root / "whisper" / "Release" / "whisper-cli.exe"

    model = root / "whisper" / "models" / "ggml-small.bin"

    if not executable.is_file():
        raise FileNotFoundError("Whisper executable not found.")

    if not model.is_file():
        raise FileNotFoundError("Whisper model not found.")

    with tempfile.TemporaryDirectory() as folder:

        audio_path = Path(folder) / "recording.wav"
        output_path = Path(folder) / "transcription"

        audio_path.write_bytes(audio_bytes)

        result = subprocess.run(
            [
                str(executable),
                "-m", str(model),
                "-f", str(audio_path),
                "-l", "en",
                "-t", "4",
                "-otxt",
                "-of", str(output_path),
                "-nt",
                "--prompt", "AIVA, personal AI assistant. Calendar dates, months, appointments, AM and PM."
            ],
            cwd=str(executable.parent),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
            creationflags=getattr(
                subprocess,
                "CREATE_NO_WINDOW",
                0
            )
        )

        if result.returncode != 0:
            raise RuntimeError(
                "Whisper recognition failed: "
                + result.stderr[-1000:]
            )

        transcript = output_path.with_suffix(".txt")

        if not transcript.exists():
            raise RuntimeError("No transcription generated.")

        return transcript.read_text(
            encoding="utf-8-sig"
        ).strip()


# ==================================================
# SELECT FEMININE VOICE
# ==================================================

def configure_voice(engine):

    voices = engine.getProperty("voices")

    preferred_names = [
        "zira",
        "aria",
        "jenny",
        "female"
    ]

    selected = None

    for preferred in preferred_names:

        for voice in voices:

            name = (
                str(voice.name) + " " + str(voice.id)
            ).lower()

            if preferred in name:

                selected = voice
                break

        if selected:
            break

    if selected:

        engine.setProperty(
            "voice",
            selected.id
        )

    engine.setProperty(
        "rate",
        VOICE_SPEED
    )

    engine.setProperty(
        "volume",
        VOICE_VOLUME
    )

    return engine


# ==================================================
# TEXT TO SPEECH
# ==================================================

def speak(text):

    if not isinstance(text, str) or not text.strip():
        return

    with _voice_lock:

        engine = pyttsx3.init()

        try:

            configure_voice(engine)

            engine.say(text)
            engine.runAndWait()

        finally:

            engine.stop()


# ==================================================
# AVAILABLE SYSTEM VOICES
# ==================================================


def synthesize_audio(text):

    from pathlib import Path

    if not isinstance(text, str) or not text.strip():
        raise ValueError("No speech text provided.")

    with tempfile.TemporaryDirectory() as folder:

        output = Path(folder) / "aiva_reply.wav"

        script = """
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech

$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer

try {

    $female = $speaker.GetInstalledVoices() |
        Where-Object {
            $_.Enabled -and
            $_.VoiceInfo.Gender -eq 'Female'
        } |
        Select-Object -First 1

    if ($female) {
        $speaker.SelectVoice($female.VoiceInfo.Name)
    }

    $speaker.Rate = 1
    $speaker.Volume = 100

    $speaker.SetOutputToWaveFile($env:AIVA_OUTPUT)
    $speaker.Speak($env:AIVA_TEXT)
    $speaker.SetOutputToNull()

}
finally {
    $speaker.Dispose()
}
"""

        environment = os.environ.copy()
        environment["AIVA_OUTPUT"] = str(output)
        environment["AIVA_TEXT"] = text

        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                script
            ],
            env=environment,
            capture_output=True,
            timeout=90,
            creationflags=getattr(
                subprocess,
                "CREATE_NO_WINDOW",
                0
            )
        )

        if result.returncode != 0:
            raise RuntimeError("Speech generation failed.")

        if not output.exists():
            raise RuntimeError("Audio file was not generated.")

        return output.read_bytes()


def available_voices():

    with _voice_lock:

        engine = pyttsx3.init()

        try:

            return [
                {
                    "name": voice.name,
                    "id": voice.id
                }
                for voice in engine.getProperty("voices")
            ]

        finally:

            engine.stop()


# ==================================================
# MODE-SPECIFIC GREETINGS
# ==================================================

def get_greeting(mode):

    greetings = {

        "personal": (
            "Welcome home, Diva! "
            "At your service, as always. "
            "What can I take care of for you today?"
        ),

        "professor": (
            "Hello, Professor! "
            "I am AIVA, Aqsa's personal AI agent. "
            "How may I assist you today?"
        ),

        "demo": (
            "Hello there! "
            "I am AIVA, Aqsa's personal AI assistant. "
            "Let me show you what I can do."
        )

    }

    return greetings.get(
        mode,
        greetings["demo"]
    )


# ==================================================
# TERMINAL VOICE TEST
# ==================================================

if __name__ == "__main__":

    print("AIVA Voice System")
    print("-" * 40)

    print("\nAvailable voices:")

    for voice in available_voices():
        print(voice["name"])

    print("\nTesting AIVA's voice...")

    speak(get_greeting("personal"))

    print("\nVoice test completed.")

# Speech-only pronunciation correction.

import re as _speech_re


def prepare_spoken_text(text):

    text = str(text)

    text = _speech_re.sub(
        r"\bA[\s.-]+I[\s.-]+V[\s.-]+A\b",
        "Ayva",
        text,
        flags=_speech_re.IGNORECASE
    )

    text = _speech_re.sub(
        r"\bAIVA\b",
        "Ayva",
        text,
        flags=_speech_re.IGNORECASE
    )

    return text


_original_synthesize_audio = synthesize_audio


def synthesize_audio(text):

    return _original_synthesize_audio(
        prepare_spoken_text(text)
    )

