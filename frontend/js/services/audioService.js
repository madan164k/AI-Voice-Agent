/**
 * audioService.js
 * Speech-to-Text (STT) and Text-to-Speech (TTS) integration with FastAPI.
 *
 * SECURITY:
 *  - STT: Handles 400 (audio validation failure) and 429 (rate limit) gracefully.
 *  - TTS: Text truncated to 500 chars client-side (mirrors server max).
 *         Backend also sanitizes via sanitize_for_tts() before Piper synthesis.
 */

import { API_BASE_URL } from './api.js';

// Mirror server-side MAX_TTS_CHARS (output_guardrails.py)
const MAX_TTS_TEXT_LENGTH = 500;
// Mirror server-side MAX_AUDIO_SIZE (audio_validator.py)
const MAX_AUDIO_SIZE_BYTES = 10 * 1024 * 1024;  // 10 MB

/**
 * Parse a non-OK response into a user-friendly error message.
 */
async function parseErrorResponse(response) {
  try {
    const body = await response.json();
    if (body.detail && typeof body.detail === 'string') return body.detail;
    if (body.detail && body.detail.message) return body.detail.message;
    if (body.message) return body.message;
    return `Error (${response.status})`;
  } catch {
    const text = await response.text().catch(() => '');
    return text || `Error (${response.status})`;
  }
}

/**
 * Transcribe an audio file using Faster-Whisper backend.
 * Audio is validated server-side (size, magic bytes, MIME type).
 * @param {File|Blob} audioFile
 * @returns {Promise<{ text: string, language?: string }>}
 */
export async function transcribeAudio(audioFile) {
  // Client-side size check — saves network round-trip
  if (audioFile.size > MAX_AUDIO_SIZE_BYTES) {
    const limitMB = MAX_AUDIO_SIZE_BYTES / (1024 * 1024);
    throw new Error(
      `Audio file is too large (${(audioFile.size / (1024 * 1024)).toFixed(1)}MB). ` +
      `Maximum size is ${limitMB}MB. Please record a shorter clip.`
    );
  }

  const formData = new FormData();
  formData.append('file', audioFile, audioFile.name || 'recording.webm');

  const response = await fetch(`${API_BASE_URL}/api/audio/stt`, {
    method: 'POST',
    body: formData
  });

  if (!response.ok) {
    const msg = await parseErrorResponse(response);
    if (response.status === 429) throw new Error(`⏳ ${msg}`);
    if (response.status === 400) throw new Error(`🎤 ${msg}`);
    throw new Error(`STT transcription failed: ${msg}`);
  }

  return await response.json();
}

/**
 * Synthesize speech from text using local Piper Neural TTS backend.
 * Text is pre-truncated client-side; full sanitization happens server-side.
 * @param {string} text
 * @returns {Promise<{ audioUrl: string, audioBlob: Blob }>}
 */
export async function synthesizeSpeech(text) {
  // Client-side strip + truncate before sending to backend
  let plainText = text
    .replace(/```[\s\S]*?```/g, 'Code snippet omitted.')
    .replace(/[*#`_~[\]()]/g, '')
    .trim();

  if (plainText.length > MAX_TTS_TEXT_LENGTH) {
    // Truncate at last sentence boundary if possible
    const cut = plainText.substring(0, MAX_TTS_TEXT_LENGTH);
    const lastPeriod = Math.max(cut.lastIndexOf('.'), cut.lastIndexOf('!'), cut.lastIndexOf('?'));
    plainText = lastPeriod > MAX_TTS_TEXT_LENGTH / 2
      ? cut.substring(0, lastPeriod + 1)
      : cut.trimEnd() + '.';
  }

  if (!plainText) {
    throw new Error('No speakable text to synthesize.');
  }

  const response = await fetch(`${API_BASE_URL}/api/audio/tts`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ text: plainText })
  });

  if (!response.ok) {
    const msg = await parseErrorResponse(response);
    if (response.status === 429) throw new Error(`⏳ ${msg}`);
    throw new Error(`TTS synthesis failed (${response.status}): ${msg}`);
  }

  const audioBlob = await response.blob();
  const audioUrl = URL.createObjectURL(audioBlob);

  return { audioUrl, audioBlob };
}
