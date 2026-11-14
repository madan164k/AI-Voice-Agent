/**
 * storage.js
 * Manages chat sessions, messages, and history in browser LocalStorage.
 * Auto-generates conversation titles according to the user's initial question.
 */

const STORAGE_KEY = 'mcp_voice_agent_history_v1';
const ACTIVE_SESSION_KEY = 'mcp_voice_agent_active_id';

export function generateId() {
  return 'sess_' + Date.now() + '_' + Math.random().toString(36).substring(2, 8);
}

/**
 * Extracts a smart, readable title from the user's first question.
 * @param {string} prompt 
 * @returns {string} Clean title
 */
export function generateTitleFromPrompt(prompt) {
  if (!prompt || typeof prompt !== 'string') return 'New Conversation';
  
  // Clean whitespace and remove common filler words
  let clean = prompt.trim().replace(/\s+/g, ' ');
  
  // Truncate cleanly up to 45 characters
  if (clean.length > 45) {
    clean = clean.substring(0, 42).trim() + '...';
  }
  
  // Capitalize first letter
  return clean.charAt(0).toUpperCase() + clean.slice(1);
}

/**
 * Load all stored chat sessions.
 * @returns {Array} List of chat sessions
 */
export function loadSessions() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    return JSON.parse(raw);
  } catch (err) {
    console.error('Failed to load chat history from storage:', err);
    return [];
  }
}

/**
 * Save all sessions to localStorage.
 * @param {Array} sessions 
 */
export function saveSessions(sessions) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(sessions));
  } catch (err) {
    console.error('Failed to save sessions to storage:', err);
  }
}

/**
 * Get active session ID from localStorage.
 */
export function getActiveSessionId() {
  return localStorage.getItem(ACTIVE_SESSION_KEY);
}

/**
 * Set active session ID in localStorage.
 */
export function setActiveSessionId(id) {
  if (id) {
    localStorage.setItem(ACTIVE_SESSION_KEY, id);
  } else {
    localStorage.removeItem(ACTIVE_SESSION_KEY);
  }
}

/**
 * Create a new blank session.
 */
export function createNewSession(initialTitle = 'New Conversation') {
  const newSession = {
    id: generateId(),
    title: initialTitle,
    createdAt: Date.now(),
    updatedAt: Date.now(),
    messages: []
  };
  return newSession;
}
