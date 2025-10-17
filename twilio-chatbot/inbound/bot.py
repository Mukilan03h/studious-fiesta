# #
# # Copyright (c) 2025, Daily
# #
# # SPDX-License-Identifier: BSD 2-Clause License
# #

# import datetime
# import io
# import os
# import sys
# import wave
# from typing import Optional

# import aiofiles
# from dotenv import load_dotenv
# from loguru import logger
# from pipecat.audio.vad.silero import SileroVADAnalyzer
# from pipecat.frames.frames import LLMRunFrame
# from pipecat.pipeline.pipeline import Pipeline
# from pipecat.pipeline.runner import PipelineRunner
# from pipecat.pipeline.task import PipelineParams, PipelineTask
# from pipecat.processors.aggregators.llm_context import LLMContext
# from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair
# from pipecat.processors.audio.audio_buffer_processor import AudioBufferProcessor
# from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
# from pipecat.frames.frames import Frame, TranscriptionFrame, TextFrame
# from pipecat.runner.types import RunnerArguments
# from pipecat.runner.utils import parse_telephony_websocket
# from pipecat.serializers.twilio import TwilioFrameSerializer
# from pipecat.services.whisper.stt import WhisperSTTService
# from pipecat.services.google.llm import GoogleLLMService
# from pipecat.services.cartesia.tts import CartesiaTTSService
# from pipecat.transports.base_transport import BaseTransport
# from pipecat.transports.websocket.fastapi import (
#     FastAPIWebsocketParams,
#     FastAPIWebsocketTransport,
# )

# load_dotenv(override=True)


# class TranscriptionLogger(FrameProcessor):
#     """Logs transcriptions and TTS text for visibility."""
    
#     async def process_frame(self, frame: Frame, direction: FrameDirection):
#         await super().process_frame(frame, direction)
        
#         if isinstance(frame, TranscriptionFrame):
#             text = frame.text.strip()
#             if text:
#                 logger.info(f"🎤 USER SAID: '{text}'")
#                 logger.info(f"📤 SENDING TO LLM: '{text}'")
#             else:
#                 logger.warning(f"⚠️ EMPTY TRANSCRIPTION RECEIVED (Whisper returned empty/silence)")
#         elif isinstance(frame, TextFrame):
#             logger.info(f"🤖 BOT RESPONSE: '{frame.text}'")
        
#         await self.push_frame(frame, direction)


# async def save_audio(audio: bytes, sample_rate: int, num_channels: int):
#     if len(audio) > 0:
#         filename = f"recording_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.wav"
#         with io.BytesIO() as buffer:
#             with wave.open(buffer, "wb") as wf:
#                 wf.setsampwidth(2)
#                 wf.setnchannels(num_channels)
#                 wf.setframerate(sample_rate)
#                 wf.writeframes(audio)
#             async with aiofiles.open(filename, "wb") as file:
#                 await file.write(buffer.getvalue())
#         logger.info(f"Merged audio saved to {filename}")
#     else:
#         logger.info("No audio data to save")


# async def run_bot(transport: BaseTransport, handle_sigint: bool, testing: bool):
#     # Gemini LLM
#     llm = GoogleLLMService(
#         api_key=os.getenv("GEMINI_API_KEY"),
#         model="gemini-2.5-flash"
#     )

#     # Local Whisper STT (commented out Deepgram, using Whisper instead)
#     stt = WhisperSTTService(
#         model=os.getenv("WHISPER_MODEL", "base"),  # Options: tiny, base, small, medium, large
#         device=os.getenv("WHISPER_DEVICE", "cpu")  # Use "cuda" if you have GPU
#     )

#     # Cartesia TTS
#     tts = CartesiaTTSService(
#         api_key=os.getenv("CARTESIA_API_KEY"),
#         voice_id="9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
#         push_silence_after_stop=testing,
#     )

#     messages = [
#         {
#             "role": "system",
#             "content": "You are a helpful assistant in providing restaurant seat booking assistance to the user.Greet him politely and ask for the data of the restaurant name and the number of seats required.Be short and ask single question in one time and proceed with another. Donot rush be calm and polite",
#         },
#     ]

#     context = LLMContext(messages)
#     context_aggregator = LLMContextAggregatorPair(context)

#     # NOTE: Watch out! This will save all the conversation in memory. You can
#     # pass `buffer_size` to get periodic callbacks.
#     audiobuffer = AudioBufferProcessor()
    
#     # Add logger to see transcriptions and bot responses
#     transcription_logger = TranscriptionLogger()

#     pipeline = Pipeline(
#         [
#             transport.input(),  # Websocket input from client
#             stt,  # Speech-To-Text
#             transcription_logger,  # Log what user said
#             context_aggregator.user(),
#             llm,  # LLM
#             tts,  # Text-To-Speech
#             transport.output(),  # Websocket output to client
#             audiobuffer,  # Used to buffer the audio in the pipeline
#             context_aggregator.assistant(),
#         ]
#     )

#     task = PipelineTask(
#         pipeline,
#         params=PipelineParams(
#             audio_in_sample_rate=8000,
#             audio_out_sample_rate=8000,
#             enable_metrics=True,
#             enable_usage_metrics=True,
#         ),
#     )

#     @transport.event_handler("on_client_connected")
#     async def on_client_connected(transport, client):
#         # Start recording.
#         await audiobuffer.start_recording()
#         # Kick off the conversation.
#         messages.append({"role": "system", "content": "Please introduce yourself to the user."})
#         await task.queue_frames([LLMRunFrame()])

#     @transport.event_handler("on_client_disconnected")
#     async def on_client_disconnected(transport, client):
#         await task.cancel()

#     @audiobuffer.event_handler("on_audio_data")
#     async def on_audio_data(buffer, audio, sample_rate, num_channels):
#         await save_audio(audio, sample_rate, num_channels)

#     # We use `handle_sigint=False` because `uvicorn` is controlling keyboard
#     # interruptions. We use `force_gc=True` to force garbage collection after
#     # the runner finishes running a task which could be useful for long running
#     # applications with multiple clients connecting.
#     runner = PipelineRunner(handle_sigint=handle_sigint, force_gc=True)

#     await runner.run(task)


# async def bot(runner_args: RunnerArguments, testing: Optional[bool] = False):
#     """Main bot entry point compatible with Pipecat Cloud."""

#     try:
#         logger.info("Waiting for Twilio WebSocket messages...")
#         transport_type, call_data = await parse_telephony_websocket(runner_args.websocket)
#         logger.info(f"Auto-detected transport: {transport_type}")
#     except Exception as e:
#         logger.error(f"Failed to parse telephony websocket: {e}")
#         raise

#     twilio_account_sid = os.getenv("TWILIO_ACCOUNT_SID", "")
#     twilio_auth_token = os.getenv("TWILIO_AUTH_TOKEN", "")
    
#     logger.info(f"Twilio Account SID: {twilio_account_sid[:8]}..." if twilio_account_sid else "Twilio Account SID: NOT SET")
#     logger.info(f"Twilio Auth Token: {'SET' if twilio_auth_token else 'NOT SET'}")
    
#     serializer = TwilioFrameSerializer(
#         stream_sid=call_data["stream_id"],
#         call_sid=call_data["call_id"],
#         account_sid=twilio_account_sid,
#         auth_token=twilio_auth_token,
#     )

#     transport = FastAPIWebsocketTransport(
#         websocket=runner_args.websocket,
#         params=FastAPIWebsocketParams(
#             audio_in_enabled=True,
#             audio_out_enabled=True,
#             add_wav_header=False,
#             vad_analyzer=SileroVADAnalyzer(),
#             serializer=serializer,
#         ),
#     )

#     handle_sigint = runner_args.handle_sigint

#     await run_bot(transport, handle_sigint, testing)





#
# Copyright (c) 2025, Daily
#
# SPDX-License-Identifier: BSD 2-Clause License
#

import datetime
import io
import os
import sys
import wave
from typing import Optional

import aiofiles
from dotenv import load_dotenv
from loguru import logger
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.frames.frames import LLMRunFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineParams, PipelineTask
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair
from pipecat.processors.audio.audio_buffer_processor import AudioBufferProcessor
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.frames.frames import Frame, TranscriptionFrame, TextFrame
from pipecat.runner.types import RunnerArguments
from pipecat.runner.utils import parse_telephony_websocket
from pipecat.serializers.twilio import TwilioFrameSerializer
from pipecat.services.whisper.stt import WhisperSTTService
from pipecat.services.cartesia.tts import CartesiaTTSService
from pipecat.services.openai.llm import OpenAILLMService

# Ollama configuration
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma3:4b")

# Create a custom LLM service for Ollama
class OllamaLLMService(OpenAILLMService):
    def __init__(self, **kwargs):
        base_url = kwargs.pop("base_url", OLLAMA_BASE_URL)
        model = kwargs.pop("model", OLLAMA_MODEL)
        super().__init__(
            api_key="ollama",  # API key not needed for local Ollama
            model=model,
            base_url=f"{base_url.rstrip('/')}/v1",  # Ollama's OpenAI-compatible API endpoint
            **kwargs
        )
from pipecat.transports.base_transport import BaseTransport
from pipecat.transports.websocket.fastapi import (
    FastAPIWebsocketParams,
    FastAPIWebsocketTransport,
)

load_dotenv(override=True)


class TranscriptionLogger(FrameProcessor):
    """Logs transcriptions and TTS text for visibility."""
    
    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        
        if isinstance(frame, TranscriptionFrame):
            text = frame.text.strip()
            if text:
                logger.info(f"🎤 USER SAID: '{text}'")
                logger.info(f"📤 SENDING TO LLM: '{text}'")
            else:
                logger.warning(f"⚠️ EMPTY TRANSCRIPTION RECEIVED (Whisper returned empty/silence)")
        elif isinstance(frame, TextFrame):
            logger.info(f"🤖 BOT RESPONSE: '{frame.text}'")
        
        await self.push_frame(frame, direction)


async def save_audio(audio: bytes, sample_rate: int, num_channels: int):
    if len(audio) > 0:
        filename = f"recording_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.wav"
        with io.BytesIO() as buffer:
            with wave.open(buffer, "wb") as wf:
                wf.setsampwidth(2)
                wf.setnchannels(num_channels)
                wf.setframerate(sample_rate)
                wf.writeframes(audio)
            async with aiofiles.open(filename, "wb") as file:
                await file.write(buffer.getvalue())
        logger.info(f"Merged audio saved to {filename}")
    else:
        logger.info("No audio data to save")


async def run_bot(transport: BaseTransport, handle_sigint: bool, testing: bool):
    # Ollama LLM with Gemma 4B
    llm = OllamaLLMService(
        base_url=OLLAMA_BASE_URL,
        model=OLLAMA_MODEL,
        temperature=0.7,
        top_p=0.9,
        max_tokens=2048,
        timeout=60.0
    )

    # Local Whisper STT (commented out Deepgram, using Whisper instead)
    stt = WhisperSTTService(
        model=os.getenv("WHISPER_MODEL", "base"),  # Options: tiny, base, small, medium, large
        device=os.getenv("WHISPER_DEVICE", "cpu")  # Use "cuda" if you have GPU
    )

    # Cartesia TTS
    tts = CartesiaTTSService(
        api_key=os.getenv("CARTESIA_API_KEY"),
        voice_id="9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
        push_silence_after_stop=testing,
    )

    messages = [
        {
            "role": "system",
            "content": "You are a helpful assistant in providing restaurant seat booking assistance to the user.Greet him politely and ask for the data of the restaurant name and the number of seats required.Be short and ask single question in one time and proceed with another. Donot rush be calm and polite",
        },
    ]

    context = LLMContext(messages)
    context_aggregator = LLMContextAggregatorPair(context)

    # NOTE: Watch out! This will save all the conversation in memory. You can
    # pass `buffer_size` to get periodic callbacks.
    audiobuffer = AudioBufferProcessor()
    
    # Add logger to see transcriptions and bot responses
    transcription_logger = TranscriptionLogger()

    pipeline = Pipeline(
        [
            transport.input(),  # Websocket input from client
            stt,  # Speech-To-Text
            transcription_logger,  # Log what user said
            context_aggregator.user(),
            llm,  # LLM
            tts,  # Text-To-Speech
            transport.output(),  # Websocket output to client
            audiobuffer,  # Used to buffer the audio in the pipeline
            context_aggregator.assistant(),
        ]
    )

    task = PipelineTask(
        pipeline,
        params=PipelineParams(
            audio_in_sample_rate=8000,
            audio_out_sample_rate=8000,
            enable_metrics=True,
            enable_usage_metrics=True,
        ),
    )

    @transport.event_handler("on_client_connected")
    async def on_client_connected(transport, client):
        # Start recording.
        await audiobuffer.start_recording()
        # Kick off the conversation.
        messages.append({"role": "system", "content": "Please introduce yourself to the user."})
        await task.queue_frames([LLMRunFrame()])

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport, client):
        await task.cancel()

    @audiobuffer.event_handler("on_audio_data")
    async def on_audio_data(buffer, audio, sample_rate, num_channels):
        await save_audio(audio, sample_rate, num_channels)

    # We use `handle_sigint=False` because `uvicorn` is controlling keyboard
    # interruptions. We use `force_gc=True` to force garbage collection after
    # the runner finishes running a task which could be useful for long running
    # applications with multiple clients connecting.
    runner = PipelineRunner(handle_sigint=handle_sigint, force_gc=True)

    await runner.run(task)


async def bot(runner_args: RunnerArguments, testing: Optional[bool] = False):
    """Main bot entry point compatible with Pipecat Cloud."""

    try:
        logger.info("Waiting for Twilio WebSocket messages...")
        transport_type, call_data = await parse_telephony_websocket(runner_args.websocket)
        logger.info(f"Auto-detected transport: {transport_type}")
    except Exception as e:
        logger.error(f"Failed to parse telephony websocket: {e}")
        raise

    twilio_account_sid = os.getenv("TWILIO_ACCOUNT_SID", "")
    twilio_auth_token = os.getenv("TWILIO_AUTH_TOKEN", "")
    
    logger.info(f"Twilio Account SID: {twilio_account_sid[:8]}..." if twilio_account_sid else "Twilio Account SID: NOT SET")
    logger.info(f"Twilio Auth Token: {'SET' if twilio_auth_token else 'NOT SET'}")
    
    serializer = TwilioFrameSerializer(
        stream_sid=call_data["stream_id"],
        call_sid=call_data["call_id"],
        account_sid=twilio_account_sid,
        auth_token=twilio_auth_token,
    )

    transport = FastAPIWebsocketTransport(
        websocket=runner_args.websocket,
        params=FastAPIWebsocketParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            add_wav_header=False,
            vad_analyzer=SileroVADAnalyzer(),
            serializer=serializer,
        ),
    )

    handle_sigint = runner_args.handle_sigint

    await run_bot(transport, handle_sigint, testing)
