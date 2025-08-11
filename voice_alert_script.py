import os
import queue
import threading
import sounddevice as sd
from vosk import Model, KaldiRecognizer
import json
from rapidfuzz import fuzz
import simpleaudio as sa
import tkinter as tk
from tkinter import ttk
from datetime import datetime

MODEL_PATH = 'model-en'  # Change if your model folder is different
ALERT_WAV = 'beep.wav'   # Place a suitable WAV file in your project folder

class VoiceAlertSystem:
    def __init__(self, master):
        self.master = master
        self.master.title('Voice Name Alert')
        self.model = Model(MODEL_PATH)
        self.q = queue.Queue()
        self.listening = False
        self.stream = None
        self.target_name = tk.StringVar(value="Om")
        self.volume = tk.DoubleVar(value=0.7)
        self.detection_history = []
        self._setup_ui()

    def _setup_ui(self):
        # Name input
        ttk.Label(self.master, text="Detect Name:").grid(row=0, column=0)
        ttk.Entry(self.master, textvariable=self.target_name, width=20).grid(row=0, column=1)
        # Volume slider
        ttk.Label(self.master, text="Alert Volume:").grid(row=1, column=0)
        ttk.Scale(self.master, variable=self.volume, from_=0, to=1, orient='horizontal').grid(row=1, column=1)
        # Control buttons
        self.listen_btn = ttk.Button(self.master, text='Start Listening', command=self._toggle_listen)
        self.listen_btn.grid(row=2, column=0)
        ttk.Button(self.master, text="Test Beep", command=self._play_beep).grid(row=2, column=1)
        # Detection history
        self.history_box = tk.Text(self.master, height=8, width=35, state='disabled')
        self.history_box.grid(row=3, column=0, columnspan=2, pady=4)
        # Status
        self.status_label = ttk.Label(self.master, text="Status: Ready")
        self.status_label.grid(row=4, column=0, columnspan=2, pady=4)

    def _play_beep(self):
        try:
            wave_obj = sa.WaveObject.from_wave_file(ALERT_WAV)
            play = wave_obj.play()
            play.wait_done()  # Ensures the beep finishes
        except Exception as e:
            self._set_status(f"Error playing beep: {e}")

    def _toggle_listen(self):
        if not self.listening:
            self.listening = True
            self.listen_btn.config(text="Stop Listening")
            threading.Thread(target=self._listen, daemon=True).start()
        else:
            self.listening = False
            self.listen_btn.config(text="Start Listening")
            self._set_status("Stopped")

    def _set_status(self, msg):
        self.status_label.config(text=f"Status: {msg}")

    def _update_history(self, text, confidence):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = f"{timestamp}: '{text}' ({confidence:.1f}%)"
        self.detection_history.append(entry)
        self.history_box.config(state='normal')
        self.history_box.insert('end', entry + '\n')
        self.history_box.see('end')
        self.history_box.config(state='disabled')

    def _listen(self):
        try:
            # Set up Vosk recognizer
            recognizer = KaldiRecognizer(self.model, 16000)
            with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype='int16',
                                   channels=1, callback=lambda indata, frames, time, status: self.q.put(bytes(indata))):
                self._set_status("Listening...")
                while self.listening:
                    data = self.q.get()
                    if recognizer.AcceptWaveform(data):
                        res = json.loads(recognizer.Result())
                        text = res.get('text', '')
                        if text:
                            name = self.target_name.get().lower()
                            score = fuzz.ratio(name, text.lower())
                            if score >= 80:  # Tune threshold as needed
                                self._set_status(f"Name detected: {text}")
                                self._play_beep()
                                self._update_history(text, score)
                            else:
                                self._set_status(f"Heard: {text}")
        except Exception as e:
            self._set_status(f"Error: {e}")
        finally:
            self.listening = False
            self.listen_btn.config(text="Start Listening")
            self._set_status("Ready")

if __name__ == "__main__":
    root = tk.Tk()
    app = VoiceAlertSystem(root)
    root.mainloop()
