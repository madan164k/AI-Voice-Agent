/**
 * chatService.js
 * Handles text queries and streaming responses with FastAPI RAG backend.
 *
 * SECURITY: Handles guardrail block responses (HTTP 400 / 429) gracefully,
 * enforces client-side max query length before sending.
 */

import { API_BASE_URL } from './api.js';

// Client-side mirror of server-side max (schemas.py ChatRequest.query max_length)
const MAX_QUERY_LENGTH = 1000;

/**
 * Client-side pre-validation before network request.
 * @param {string} query
 * @throws {Error} if query is invalid
 */
function validateQuery(query) {
  if (!query || typeof query !== 'string') {
    throw new Error('Please enter a valid question.');
  }
  const trimmed = query.trim();
  if (trimmed.length < 2) {
    throw new Error('Question is too short. Please type at least 2 characters.');
  }
  if (trimmed.length > MAX_QUERY_LENGTH) {
    throw new Error(
      `Question is too long (${trimmed.length} chars). Maximum is ${MAX_QUERY_LENGTH} characters.`
    );
  }
}

/**
 * Parse guardrail error responses from backend (400 / 429).
 * Extracts user-friendly message from the JSON detail.
 */
async function parseErrorResponse(response) {
  try {
    const body = await response.json();
    // Guardrail block (400) — detail has .message
    if (body.detail && typeof body.detail === 'object' && body.detail.message) {
      return body.detail.message;
    }
    // Rate limit (429) — body.message
    if (body.message) {
      return body.message;
    }
    // Pydantic validation error
    if (body.detail && Array.isArray(body.detail)) {
      return body.detail.map(d => d.msg || d.message || JSON.stringify(d)).join('; ');
    }
    // Plain string detail
    if (typeof body.detail === 'string') {
      return body.detail;
    }
    return `Server error (${response.status})`;
  } catch (e) {
    // Response was not JSON
    const text = await response.text().catch(() => '');
    return text || `Server error (${response.status})`;
  }
}

/**
 * Send standard query to /api/chat
 * @param {string} query
 * @param {number} topK
 * @returns {Promise<{ query: string, answer: string, sources: Array, flagged?: boolean, disclaimer?: string }>}
 */
export async function sendChatMessage(query, topK = 4) {
  // Client-side validation first
  validateQuery(query);

  const response = await fetch(`${API_BASE_URL}/api/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      query: query.trim(),
      top_k: topK
    })
  });

  if (!response.ok) {
    const userMessage = await parseErrorResponse(response);

    // Special handling for rate limit
    if (response.status === 429) {
      throw new Error(`⏳ ${userMessage}`);
    }

    // Guardrail block (400) — show the guardrail's safe message
    if (response.status === 400) {
      throw new Error(`🛡️ ${userMessage}`);
    }

    throw new Error(`Server error (${response.status}): ${userMessage}`);
  }

  return await response.json();
}

/**
 * Stream chat response using SSE (/api/chat/stream)
 * @param {string} query
 * @param {Function} onChunk - Receives tokens as they arrive
 * @param {Function} onDone - Called when complete with final answer & sources
 * @param {Function} onError - Called on stream failure
 */
export async function streamChatMessage(query, onChunk, onDone, onError) {
  try {
    // Client-side validation
    validateQuery(query);

    const response = await fetch(`${API_BASE_URL}/api/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        query: query.trim(),
        top_k: 4
      })
    });

    if (!response.ok) {
      const userMessage = await parseErrorResponse(response);
      if (response.status === 429) {
        throw new Error(`⏳ ${userMessage}`);
      }
      if (response.status === 400) {
        throw new Error(`🛡️ ${userMessage}`);
      }
      throw new Error(`Streaming failed (${response.status}): ${userMessage}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';
    let accumulatedText = '';
    let sources = [];

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop(); // Keep uncompleted line

      for (const line of lines) {
        const trimmed = line.trim();
        if (!trimmed || !trimmed.startsWith('data:')) continue;

        const payloadStr = trimmed.replace(/^data:\s*/, '');
        if (payloadStr === '[DONE]') {
          continue;
        }

        try {
          const parsed = JSON.parse(payloadStr);

          // If output guardrail flagged during streaming, show the safe response
          if (parsed.flagged) {
            accumulatedText = parsed.token || accumulatedText;
            if (onChunk) onChunk(parsed.token || '', accumulatedText);
            continue;
          }

          if (parsed.token) {
            accumulatedText += parsed.token;
            if (onChunk) onChunk(parsed.token, accumulatedText);
          }
          if (parsed.sources) {
            sources = parsed.sources;
          }
        } catch (e) {
          // If plain text token
          accumulatedText += payloadStr;
          if (onChunk) onChunk(payloadStr, accumulatedText);
        }
      }
    }

    if (onDone) onDone({ answer: accumulatedText, sources });
  } catch (err) {
    console.error('Chat stream error:', err);
    if (onError) onError(err);
  }
}
