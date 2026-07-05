"""
Background voice listener for "fire" / "water" / "air" / "earth".

Two responsiveness changes vs. a naive listen-loop:
  1. `listen_in_background` keeps the mic continuously open and calls a
     callback per detected phrase, instead of manually re-opening the
     microphone context each loop (which adds real delay).
  2. Each phrase's network recognition call runs in its own short-lived
     thread, so the listener is free to start capturing the *next* word
     immediately instead of waiting for the previous one's API round-trip.
  3. Short pause/phrase thresholds end a one-word phrase almost as soon as
     you stop speaking, rather than waiting for a long silence window.

This still uses cloud speech (Google Web Speech via `speech_recognition`),
so there's an unavoidable ~200-500ms network round trip per word. For
truly instant, offline, no-network detection use `VoskVoiceListener`
below instead (see README for the one-time model download) — it streams
partial transcripts as you speak, so it can catch a keyword mid-utterance.
"""

import queue
import threading


class VoiceListener:
    COMMANDS = ("fire", "water", "air", "earth")

    def __init__(self, mic_index=None, energy_threshold=250):
        import speech_recognition as sr  # imported lazily so --no-voice works
        # without PyAudio/speech_recognition installed.
        self.sr = sr
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = energy_threshold
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.3       # end phrase quickly after silence
        self.recognizer.non_speaking_duration = 0.2
        self.recognizer.phrase_threshold = 0.2
        self.mic_index = mic_index

        self.command_queue = queue.Queue()
        self.last_heard = ""
        self._mic = None
        self._stop_listening = None

    def start(self):
        self._mic = self.sr.Microphone(device_index=self.mic_index)
        with self._mic as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=0.6)
        # phrase_time_limit caps how long a single utterance can run; short
        # since commands are single words.
        self._stop_listening = self.recognizer.listen_in_background(
            self._mic, self._on_audio, phrase_time_limit=2.0
        )

    def _on_audio(self, recognizer, audio):
        # Runs on the listener's internal thread; hand recognition off to
        # its own thread immediately so the mic keeps listening without
        # waiting on this word's network round-trip.
        threading.Thread(target=self._recognize, args=(audio,), daemon=True).start()

    def _recognize(self, audio):
        try:
            text = self.recognizer.recognize_google(audio).lower()
        except (self.sr.UnknownValueError, self.sr.RequestError):
            return
        self.last_heard = text
        for cmd in self.COMMANDS:
            if cmd in text:
                self.command_queue.put(cmd)
                break

    def stop(self):
        if self._stop_listening:
            self._stop_listening(wait_for_stop=False)

    def poll(self):
        """Return the latest voice command since the last poll, or None."""
        latest = None
        try:
            while True:
                latest = self.command_queue.get_nowait()
        except queue.Empty:
            pass
        return latest


class VoskVoiceListener:
    """
    Fully offline, streaming keyword spotting via Vosk — no network round
    trip, and it checks *partial* results, so it can fire the instant the
    word is recognizable mid-utterance rather than waiting for silence.

    Setup:
        pip install vosk sounddevice
        # download + unzip a small model, e.g.:
        # https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
        python main.py --engine vosk --vosk-model /path/to/vosk-model-small-en-us-0.15
    """

    COMMANDS = ("fire", "water", "air", "earth")

    def __init__(self, model_path, mic_index=None, sample_rate=16000):
        import vosk
        import sounddevice as sd

        vosk.SetLogLevel(-1)
        self.vosk = vosk
        self.sd = sd
        self.model = vosk.Model(model_path)
        self.recognizer = vosk.KaldiRecognizer(self.model, sample_rate)
        self.sample_rate = sample_rate
        self.mic_index = mic_index

        self.command_queue = queue.Queue()
        self.last_heard = ""
        self._stream = None
        self._last_partial = ""

    def start(self):
        def callback(indata, frames, time_info, status):
            data = bytes(indata)
            if self.recognizer.AcceptWaveform(data):
                self._handle_text(self.recognizer.Result(), final=True)
            else:
                self._handle_text(self.recognizer.PartialResult(), final=False)

        self._stream = self.sd.RawInputStream(
            samplerate=self.sample_rate, blocksize=4000, dtype="int16",
            channels=1, device=self.mic_index, callback=callback,
        )
        self._stream.start()

    def _handle_text(self, result_json, final):
        import json
        payload = json.loads(result_json)
        text = (payload.get("text") if final else payload.get("partial", "")) or ""
        text = text.lower()
        if not text or text == self._last_partial:
            return
        self._last_partial = text if not final else ""
        self.last_heard = text
        for cmd in self.COMMANDS:
            if cmd in text:
                self.command_queue.put(cmd)
                break

    def stop(self):
        if self._stream:
            self._stream.stop()
            self._stream.close()

    def poll(self):
        latest = None
        try:
            while True:
                latest = self.command_queue.get_nowait()
        except queue.Empty:
            pass
        return latest
