"""
Hume AI Voice Integration for iTHEIA Training Assistant
Provides conversational voice interface with emotional intelligence
"""

import asyncio
import json
from typing import Optional, Callable
from hume import AsyncHumeClient, MicrophoneInterface
import threading


class HumeVoiceHandler:
    """Handles Hume EVI voice sessions with RAG context injection"""
    
    def __init__(self, config_id: str, api_key: str, secret_key: str):
        self.config_id = config_id
        self.api_key = api_key
        self.secret_key = secret_key
        self.client = None
        self.socket = None
        self.is_active = False
        self.transcript_callback = None
        self.rag_callback = None
        
    def set_transcript_callback(self, callback: Callable[[str, str], None]):
        """Set callback for displaying transcripts (user_text, assistant_text)"""
        self.transcript_callback = callback
        
    def set_rag_callback(self, callback: Callable[[str], dict]):
        """Set callback for RAG retrieval (returns context dict)"""
        self.rag_callback = callback
    
    async def start_session(self):
        """Initialize and start Hume voice session"""
        try:
            # For EVI, use the secret key (not the regular API key)
            # The secret key is what authenticates websocket connections
            self.client = AsyncHumeClient(api_key=self.secret_key)
            
            # Connect to chat with config_id
            async with self.client.empathic_voice.chat.connect(
                config_id=self.config_id
            ) as socket:
                self.socket = socket
                self.is_active = True
                
                # Start message handler
                asyncio.create_task(self._message_loop())
                
                # Start microphone interface
                microphone_task = asyncio.create_task(
                    MicrophoneInterface.start(
                        socket=self.socket,
                        allow_user_interrupt=True
                    )
                )
                
                # Keep connection alive
                await microphone_task
            
            return True
            
        except Exception as e:
            print(f"Error starting Hume session: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def _message_loop(self):
        """Listen for messages from Hume"""
        try:
            async for message in self.socket.iter_messages():
                await self._handle_message(message)
        except Exception as e:
            print(f"Message loop error: {e}")
            self.is_active = False
    
    async def stop_session(self):
        """End voice session and cleanup"""
        self.is_active = False
        if self.socket:
            await self.socket.close()
            self.socket = None
        if self.client:
            self.client = None
    
    async def _handle_message(self, message):
        """Process messages from Hume EVI"""
        try:
            msg_type = message.type if hasattr(message, 'type') else None
            
            # User speech transcription
            if msg_type == "user_message" or (hasattr(message, 'message') and hasattr(message.message, 'role') and message.message.role == "user"):
                user_text = message.message.content if hasattr(message, 'message') else str(message)
                if self.transcript_callback:
                    self.transcript_callback(user_text, None)
                
                # Trigger RAG retrieval if callback exists
                if self.rag_callback and user_text:
                    context = self.rag_callback(user_text)
                    await self._inject_rag_context(context)
            
            # Assistant response
            elif msg_type == "assistant_message" or (hasattr(message, 'message') and hasattr(message.message, 'role') and message.message.role == "assistant"):
                assistant_text = message.message.content if hasattr(message, 'message') else str(message)
                if self.transcript_callback:
                    self.transcript_callback(None, assistant_text)
                    
        except Exception as e:
            print(f"Error handling message: {e}")
    
    async def _inject_rag_context(self, context: dict):
        """Send RAG context to Hume as system knowledge"""
        try:
            if not self.socket or not context:
                return
            
            # Format retrieved chunks as context
            context_text = "Based on the iTHEIA operator manual:\n\n"
            
            if context.get('answer'):
                context_text += f"{context['answer']}\n\n"
            
            if context.get('sources'):
                context_text += "Key references:\n"
                for source in context['sources'][:2]:
                    page = source['metadata']['page']
                    content = source['content'][:150]
                    context_text += f"Page {page}: {content}...\n"
            
            # Send as user input to inform next response
            await self.socket.send_user_input(context_text)
            
        except Exception as e:
            print(f"Error injecting RAG context: {e}")


class HumeVoiceManager:
    """Simplified synchronous wrapper for GUI integration"""
    
    def __init__(self, config_id: str, api_key: str, secret_key: str):
        self.handler = HumeVoiceHandler(config_id, api_key, secret_key)
        self.loop = None
        self.thread = None
        
    def start(self, transcript_callback, rag_callback):
        """Start voice session in background thread"""
        self.handler.set_transcript_callback(transcript_callback)
        self.handler.set_rag_callback(rag_callback)
        
        def run_async():
            self.loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.loop)
            success = self.loop.run_until_complete(self.handler.start_session())
            if success and self.handler.is_active:
                self.loop.run_forever()
        
        self.thread = threading.Thread(target=run_async, daemon=True)
        self.thread.start()
        
        # Give it a moment to initialize
        import time
        time.sleep(1)
        
        return True
    
    def stop(self):
        """Stop voice session"""
        if self.loop and self.handler.is_active:
            asyncio.run_coroutine_threadsafe(
                self.handler.stop_session(),
                self.loop
            )
            if self.loop:
                self.loop.call_soon_threadsafe(self.loop.stop)
    
    def is_active(self):
        """Check if voice session is active"""
        return self.handler.is_active
