import sounddevice as sd
import wave
import numpy as np
import os
import tkinter as tk
from tkinter import messagebox, filedialog
import threading
import subprocess
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import noisereduce as nr
import pyaudio
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Default save folder
SAVE_FOLDER = os.path.join(os.getcwd(), "Recordings")
if not os.path.exists(SAVE_FOLDER):
    os.makedirs(SAVE_FOLDER)

# Check if a microphone is available
def check_microphone():
    devices = sd.query_devices()
    input_devices = [device for device in devices if device["max_input_channels"] > 0]
    if not input_devices:
        messagebox.showerror("No Microphone Found", "No microphone detected! Please plug in a microphone and restart.")
        return False
    return True

# Function to record audio with visualization
def record_audio(filename, duration, samplerate=44100):
    if not check_microphone():
        return

    messagebox.showinfo("Recording", "Recording started. Speak now!")
    
    global audio_data
    audio_data = sd.rec(int(samplerate * duration), samplerate=samplerate, channels=1, dtype='float32')
    sd.wait()

    # Noise Reduction
    reduced_audio = nr.reduce_noise(y=audio_data.flatten(), sr=samplerate)

    # Save as WAV file
    scaled_audio = np.int16(reduced_audio * 32767)  # Convert to 16-bit PCM
    with wave.open(filename, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(samplerate)
        wf.writeframes(scaled_audio.tobytes())

    messagebox.showinfo("Success", f"Audio saved as {filename}")

# Function to update the waveform in real-time
def update_plot(frame):
    if 'audio_data' in globals():
        ax.clear()
        ax.plot(audio_data)
        ax.set_ylim([-1, 1])
        ax.set_title("Live Audio Waveform")

# GUI Function to start recording
def start_recording():
    try:
        duration = int(duration_entry.get())
        if duration <= 0:
            messagebox.showerror("Invalid Input", "Please enter a valid duration (greater than 0).")
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".wav",
            filetypes=[("WAV files", "*.wav")],
            initialdir=SAVE_FOLDER
        )
        if not filename:
            return  # User cancelled file save

        threading.Thread(target=record_audio, args=(filename, duration), daemon=True).start()
    except ValueError:
        messagebox.showerror("Invalid Input", "Please enter a valid number for duration.")

# Function to play selected recording using pyaudio
def play_audio():
    filename = filedialog.askopenfilename(
        filetypes=[("WAV files", "*.wav")],
        initialdir=SAVE_FOLDER
    )
    if not filename:
        return

    # Open the WAV file
    wf = wave.open(filename, 'rb')
    
    # Initialize pyaudio
    p = pyaudio.PyAudio()
    
    # Open a stream for audio playback
    stream = p.open(format=p.get_format_from_width(wf.getsampwidth()),
                    channels=wf.getnchannels(),
                    rate=wf.getframerate(),
                    output=True)

    # Read and play audio in chunks
    chunk_size = 1024
    data = wf.readframes(chunk_size)
    while data:
        stream.write(data)
        data = wf.readframes(chunk_size)

    # Cleanup
    stream.stop_stream()
    stream.close()
    p.terminate()
    wf.close()

    messagebox.showinfo("Playback", "Audio playback finished.")

# Function to open the folder containing saved recordings
def open_saved_files():
    if os.path.exists(SAVE_FOLDER):
        try:
            if os.name == "nt":  # Windows
                os.startfile(SAVE_FOLDER)
            elif os.name == "posix":  # macOS & Linux
                subprocess.Popen(["xdg-open", SAVE_FOLDER])
        except Exception as e:
            messagebox.showerror("Error", f"Could not open folder: {str(e)}")
    else:
        messagebox.showwarning("No Files", "No recordings found!")

# GUI Function to check microphone status
def check_devices():
    if check_microphone():
        messagebox.showinfo("Microphone Status", "Microphone is available and ready!")

# Create GUI
root = tk.Tk()
root.title("Advanced Voice Recorder")

tk.Label(root, text="Enter Recording Duration (Seconds):").pack(pady=5)
duration_entry = tk.Entry(root)
duration_entry.pack(pady=5)

record_button = tk.Button(root, text="Start Recording", command=start_recording, bg="green", fg="white")
record_button.pack(pady=10)

play_button = tk.Button(root, text="Play Recording", command=play_audio, bg="orange", fg="white")
play_button.pack(pady=10)

check_button = tk.Button(root, text="Check Microphone", command=check_devices, bg="blue", fg="white")
check_button.pack(pady=10)

show_files_button = tk.Button(root, text="Show Saved Files", command=open_saved_files, bg="purple", fg="white")
show_files_button.pack(pady=10)

exit_button = tk.Button(root, text="Exit", command=root.quit, bg="red", fg="white")
exit_button.pack(pady=10)

# Create Matplotlib figure for live visualization
fig, ax = plt.subplots(figsize=(4, 2))
canvas = FigureCanvasTkAgg(fig, master=root)
canvas.get_tk_widget().pack(pady=10)

# Set up live updating animation
ani = animation.FuncAnimation(fig, update_plot, interval=100)

root.mainloop()