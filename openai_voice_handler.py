"""
OpenAI Voice Handler - TTS and STT using OpenAI API
Uses OpenAI's TTS (text-to-speech) and Whisper (speech-to-text)
"""

import openai
import pyaudio
import wave
import threading
import time
from pathlib import Path
import tempfile

class OpenAIVoiceHandler:
    """Handles voice interaction using OpenAI TTS and Whisper STT"""
    
    def __init__(self, api_key):
        """Initialize OpenAI client"""
        self.client = openai.OpenAI(api_key=api_key)
        self.is_recording = False
        self.audio_frames = []
        self.audio = None
        self.stream = None
        
        # Audio settings
        self.CHUNK = 1024
        self.FORMAT = pyaudio.paInt16
        self.CHANNELS = 1
        self.RATE = 16000
        
    def speak(self, text):
        """Convert text to speech and play it"""
        try:
            # Generate speech using OpenAI TTS
            response = self.client.audio.speech.create(
                model="tts-1",
                voice="alloy",  # Options: alloy, echo, fable, onyx, nova, shimmer
                input=text
            )
            
            # Save to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as tmp_file:
                tmp_file.write(response.content)
                tmp_path = tmp_file.name
            
            # Play audio using pygame (no window)
            import pygame
            pygame.mixer.init()
            pygame.mixer.music.load(tmp_path)
            pygame.mixer.music.play()
            
            # Wait for audio to finish
            while pygame.mixer.music.get_busy():
                import time
                time.sleep(0.1)
            
            # Cleanup
            pygame.mixer.quit()
            Path(tmp_path).unlink(missing_ok=True)
            
            return True
            
        except Exception as e:
            print(f"TTS Error: {e}")
            return False
    
    def start_recording(self):
        """Start recording audio from microphone"""
        try:
            self.audio = pyaudio.PyAudio()
            self.stream = self.audio.open(
                format=self.FORMAT,
                channels=self.CHANNELS,
                rate=self.RATE,
                input=True,
                frames_per_buffer=self.CHUNK
            )
            
            self.is_recording = True
            self.audio_frames = []
            
            # Record in background thread
            def record():
                while self.is_recording:
                    data = self.stream.read(self.CHUNK)
                    self.audio_frames.append(data)
            
            self.record_thread = threading.Thread(target=record, daemon=True)
            self.record_thread.start()
            
            return True
            
        except Exception as e:
            print(f"Recording Error: {e}")
            return False
    
    def stop_recording(self):
        """Stop recording and return transcription"""
        try:
            self.is_recording = False
            time.sleep(0.1)  # Let thread finish
            
            # Stop stream
            if self.stream:
                self.stream.stop_stream()
                self.stream.close()
            if self.audio:
                self.audio.terminate()
            
            # Save to temporary WAV file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp_file:
                tmp_path = tmp_file.name
            
            wf = wave.open(tmp_path, 'wb')
            wf.setnchannels(self.CHANNELS)
            wf.setsampwidth(self.audio.get_sample_size(self.FORMAT))
            wf.setframerate(self.RATE)
            wf.writeframes(b''.join(self.audio_frames))
            wf.close()
            
            # Transcribe using Whisper
            with open(tmp_path, 'rb') as audio_file:
                transcript = self.client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file
                )
            
            # Cleanup
            Path(tmp_path).unlink(missing_ok=True)
            
            return transcript.text
            
        except Exception as e:
            print(f"Transcription Error: {e}")
            return None


class OpenAIVoiceManager:
    """Synchronous wrapper for GUI integration"""
    
    def __init__(self, api_key):
        """Initialize voice handler"""
        self.handler = OpenAIVoiceHandler(api_key)
        self.active = False
        self.conversation_active = False
        self.transcript_callback = None
        self.rag_callback = None
        self.conversation_thread = None
    
    def start(self, transcript_callback, rag_callback):
        """Start voice session"""
        self.transcript_callback = transcript_callback
        self.rag_callback = rag_callback
        self.active = True
        return True
    
    def stop(self):
        """Stop voice session"""
        self.active = False
        self.conversation_active = False
        if self.handler.is_recording:
            self.handler.stop_recording()
    
    def start_conversation(self):
        """Start continuous conversation mode"""
        self.conversation_active = True
    
    def stop_conversation(self):
        """Stop continuous conversation mode"""
        self.conversation_active = False
        if self.handler.is_recording:
            self.handler.stop_recording()
    
    def start_listening(self):
        """Start listening for user input"""
        return self.handler.start_recording()
    
    def stop_listening(self):
        """Stop listening and get transcription"""
        return self.handler.stop_recording()
    
    def speak(self, text):
        """Speak the given text"""
        return self.handler.speak(text)
    
    def is_active(self):
        """Check if voice session is active"""
        return self.active
    
    def is_conversing(self):
        """Check if currently in conversation"""
        return self.conversation_active
