import React, { useState, useEffect } from 'https://esm.sh/react@18';
import Header from './components/Header.js';
import Sidebar from './components/Sidebar.js';
import ChatArea from './components/ChatArea.js';
import ChatInput from './components/ChatInput.js';

import { checkBackendHealth } from './services/api.js';
import { sendChatMessage } from './services/chatService.js';
import { transcribeAudio } from './services/audioService.js';
import { 
  loadSessions, 
  saveSessions, 
  getActiveSessionId, 
  setActiveSessionId, 
  createNewSession, 
  generateTitleFromPrompt 
} from './utils/storage.js';

export default function App() {
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveId] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [autoSpeak, setAutoSpeak] = useState(true);
  const [backendStatus, setBackendStatus] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // Initialize sessions and active session
  useEffect(() => {
    const stored = loadSessions();
    if (stored && stored.length > 0) {
      setSessions(stored);
      const savedActive = getActiveSessionId();
      if (savedActive && stored.some(s => s.id === savedActive)) {
        setActiveId(savedActive);
      } else {
        setActiveId(stored[0].id);
        setActiveSessionId(stored[0].id);
      }
    } else {
      const initial = createNewSession();
      setSessions([initial]);
      setActiveId(initial.id);
      setActiveSessionId(initial.id);
      saveSessions([initial]);
    }

    // Health check
    checkBackendHealth().then(status => setBackendStatus(status));
  }, []);

  // Save sessions to localStorage on state changes
  const updateSessions = (newSessions) => {
    setSessions(newSessions);
    saveSessions(newSessions);
  };

  // Get active session object
  const activeSession = sessions.find(s => s.id === activeSessionId) || sessions[0] || null;
  const messages = activeSession ? activeSession.messages : [];

  // Start a new conversation
  const handleNewChat = () => {
    const newSession = createNewSession();
    const updated = [newSession, ...sessions];
    setActiveId(newSession.id);
    setActiveSessionId(newSession.id);
    updateSessions(updated);
  };

  // Delete a session
  const handleDeleteSession = (sessionId) => {
    const filtered = sessions.filter(s => s.id !== sessionId);
    if (filtered.length === 0) {
      const fresh = createNewSession();
      filtered.push(fresh);
    }
    if (activeSessionId === sessionId) {
      setActiveId(filtered[0].id);
      setActiveSessionId(filtered[0].id);
    }
    updateSessions(filtered);
  };

  // Send a text message to FastAPI RAG backend
  const handleSendMessage = async (userText) => {
    if (!userText.trim() || isLoading || !activeSession) return;

    const userMessage = {
      id: 'msg_' + Date.now(),
      sender: 'user',
      text: userText,
      timestamp: Date.now()
    };

    // If this is the first message in this conversation, generate a smart title from the question!
    let sessionTitle = activeSession.title;
    const isFirstQuestion = activeSession.messages.length === 0 || activeSession.title === 'New Conversation';
    if (isFirstQuestion) {
      sessionTitle = generateTitleFromPrompt(userText);
    }

    const updatedMessagesWithUser = [...activeSession.messages, userMessage];

    // Optimistically update UI
    const updatedSessions = sessions.map(s => {
      if (s.id === activeSession.id) {
        return {
          ...s,
          title: sessionTitle,
          messages: updatedMessagesWithUser,
          updatedAt: Date.now()
        };
      }
      return s;
    });
    updateSessions(updatedSessions);

    // Call FastAPI RAG endpoint
    setIsLoading(true);
    try {
      const responseData = await sendChatMessage(userText);

      const agentMessage = {
        id: 'msg_agent_' + Date.now(),
        sender: 'agent',
        text: responseData.answer || 'No response returned.',
        sources: responseData.sources || [],
        timestamp: Date.now()
      };

      const finalMessages = [...updatedMessagesWithUser, agentMessage];
      const finalizedSessions = sessions.map(s => {
        if (s.id === activeSession.id) {
          return {
            ...s,
            title: sessionTitle,
            messages: finalMessages,
            updatedAt: Date.now()
          };
        }
        return s;
      });
      updateSessions(finalizedSessions);
    } catch (err) {
      const errorMessage = {
        id: 'msg_err_' + Date.now(),
        sender: 'agent',
        text: `⚠️ **Error communicating with backend:** ${err.message}\n\nPlease verify that the FastAPI backend server is running on \`http://localhost:8000\`.`,
        timestamp: Date.now()
      };

      const errorSessions = sessions.map(s => {
        if (s.id === activeSession.id) {
          return {
            ...s,
            messages: [...updatedMessagesWithUser, errorMessage],
            updatedAt: Date.now()
          };
        }
        return s;
      });
      updateSessions(errorSessions);
    } finally {
      setIsLoading(false);
    }
  };

  // Handle voice recording upload (Faster-Whisper STT)
  const handleAudioRecorded = async (audioFile) => {
    setIsTranscribing(true);
    try {
      const sttResult = await transcribeAudio(audioFile);
      setIsTranscribing(false);
      if (sttResult && sttResult.text && sttResult.text.trim()) {
        await handleSendMessage(sttResult.text.trim());
      } else {
        alert('Could not detect any clear speech in the recording. Please try speaking again.');
      }
    } catch (err) {
      setIsTranscribing(false);
      alert(`Voice transcription failed: ${err.message}`);
    }
  };

  return React.createElement('div', {
    className: 'flex h-screen w-screen overflow-hidden bg-slate-950 text-slate-100 font-sans'
  }, [
    // Left Sidebar with chat history
    React.createElement(Sidebar, {
      key: 'sidebar',
      sessions: sessions,
      activeSessionId: activeSessionId,
      onSelectSession: (id) => {
        setActiveId(id);
        setActiveSessionId(id);
      },
      onNewChat: handleNewChat,
      onDeleteSession: handleDeleteSession,
      isOpen: sidebarOpen,
      onClose: () => setSidebarOpen(false)
    }),

    // Right / Main Content Area
    React.createElement('div', {
      key: 'main-content',
      className: 'flex-1 flex flex-col h-full overflow-hidden relative'
    }, [
      // Top Navigation / Header
      React.createElement(Header, {
        key: 'header',
        backendStatus: backendStatus,
        autoSpeak: autoSpeak,
        onToggleAutoSpeak: () => setAutoSpeak(!autoSpeak),
        onToggleSidebar: () => setSidebarOpen(!sidebarOpen),
        sidebarOpen: sidebarOpen,
        onNewChat: handleNewChat
      }),

      // Scrollable Chat Message History
      React.createElement(ChatArea, {
        key: 'chat-area',
        messages: messages,
        isLoading: isLoading,
        onSelectSuggestion: (query) => handleSendMessage(query),
        autoSpeak: autoSpeak
      }),

      // Bottom Message Input (Text + Voice button)
      React.createElement(ChatInput, {
        key: 'chat-input',
        onSendMessage: handleSendMessage,
        onAudioRecorded: handleAudioRecorded,
        isLoading: isLoading,
        isTranscribing: isTranscribing
      })
    ])
  ]);
}
