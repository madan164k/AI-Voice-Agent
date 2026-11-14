/**
 * api.js
 * Base configuration and HTTP client for FastAPI backend.
 */

// If served on same port (via FastAPI mount) or cross-origin (port 8000)
export const API_BASE_URL = window.location.origin.includes(':8000') 
  ? window.location.origin 
  : 'http://localhost:8000';

export async function checkBackendHealth() {
  try {
    const res = await fetch(`${API_BASE_URL}/api/health`);
    if (!res.ok) throw new Error(`Health check failed with status ${res.status}`);
    return await res.json();
  } catch (err) {
    return {
      status: 'offline',
      error: err.message
    };
  }
}
