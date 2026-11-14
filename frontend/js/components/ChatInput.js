import React, { useState, useRef, useEffect } from 'https://esm.sh/react@18';
import VoiceRecorder from './VoiceRecorder.js';
import { recorder } from '../utils/audioUtils.js';

export default function ChatInput({
  onSendMessage,
  onAudioRecorded,
  isLoading,
  isTranscribing
}) {
  const [text, setText] = useState('');
  const [isRecording, setIsRecording] = useState(false);
  const textareaRef = useRef(null);

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 160)}px`;
    }
  }, [text]);

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleSend = () => {
    const trimmed = text.trim();
    if (!trimmed || isLoading) return;
    onSendMessage(trimmed);
    setText('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleStartVoice = async () => {
    try {
      setIsRecording(true);
      await recorder.startRecording();
    } catch (err) {
      alert(`Could not start microphone: ${err.message}`);
      setIsRecording(false);
    }
  };

  const handleVoiceComplete = (audioFile) => {
    setIsRecording(false);
    onAudioRecorded(audioFile);
  };

  const handleVoiceCancel = () => {
    setIsRecording(false);
  };

  return React.createElement('div', {
    className: 'w-full max-w-4xl mx-auto px-4 pb-4 pt-2'
  }, [
    // Voice Recorder Modal/Bar
    React.createElement(VoiceRecorder, {
      key: 'voice-recorder',
      isRecording,
      onRecordingComplete: handleVoiceComplete,
      onCancel: handleVoiceCancel,
      isTranscribing
    }),

    // Input Bar
    React.createElement('div', {
      key: 'input-box',
      className: 'relative flex items-end gap-2 bg-slate-900 border border-slate-700/80 rounded-2xl p-2 shadow-2xl focus-within:border-indigo-500/80 focus-within:ring-1 focus-within:ring-indigo-500/30 transition'
    }, [
      // Voice Mic Button
      React.createElement('button', {
        key: 'mic-btn',
        type: 'button',
        onClick: handleStartVoice,
        disabled: isLoading || isRecording || isTranscribing,
        className: `p-2.5 rounded-xl transition flex items-center justify-center shrink-0 ${
          isRecording
            ? 'bg-red-500 text-white'
            : 'bg-slate-800 hover:bg-indigo-600/30 text-indigo-400 hover:text-indigo-200 border border-slate-700'
        }`,
        title: 'Speak with Voice (Whisper STT)'
      }, [
        React.createElement('svg', {
          key: 'mic-icon',
          className: 'w-5 h-5',
          fill: 'none',
          stroke: 'currentColor',
          viewBox: '0 0 24 24'
        }, [
          React.createElement('path', {
            key: 'p',
            strokeLinecap: 'round',
            strokeLinejoin: 'round',
            strokeWidth: 2,
            d: 'M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 100-6 3 3 0 000 6z'
          })
        ])
      ]),

      // Text Input (Textarea)
      React.createElement('textarea', {
        key: 'textarea',
        ref: textareaRef,
        value: text,
        onChange: (e) => setText(e.target.value),
        onKeyDown: handleKeyDown,
        placeholder: isRecording 
          ? 'Listening to microphone...' 
          : isTranscribing 
            ? 'Transcribing your speech...' 
            : 'Ask a question or click the mic to speak... (Shift + Enter for newline)',
        disabled: isLoading || isRecording || isTranscribing,
        rows: 1,
        className: 'flex-1 bg-transparent border-0 text-slate-100 placeholder-slate-500 text-sm focus:outline-none focus:ring-0 resize-none py-2 px-1 max-h-40 leading-relaxed'
      }),

      // Send Button
      React.createElement('button', {
        key: 'send-btn',
        type: 'button',
        onClick: handleSend,
        disabled: !text.trim() || isLoading || isRecording || isTranscribing,
        className: `p-2.5 rounded-xl transition flex items-center justify-center shrink-0 ${
          text.trim() && !isLoading
            ? 'bg-indigo-600 hover:bg-indigo-500 text-white shadow-lg shadow-indigo-600/30'
            : 'bg-slate-800 text-slate-600 cursor-not-allowed'
        }`,
        title: 'Send Message'
      }, [
        isLoading
          ? React.createElement('svg', {
              key: 'spinner',
              className: 'w-5 h-5 animate-spin text-white',
              fill: 'none',
              viewBox: '0 0 24 24'
            }, [
              React.createElement('circle', {
                key: 'c',
                className: 'opacity-25',
                cx: '12',
                cy: '12',
                r: '10',
                stroke: 'currentColor',
                strokeWidth: '4'
              }),
              React.createElement('path', {
                key: 'p',
                className: 'opacity-75',
                fill: 'currentColor',
                d: 'M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z'
              })
            ])
          : React.createElement('svg', {
              key: 'send-icon',
              className: 'w-5 h-5',
              fill: 'none',
              stroke: 'currentColor',
              viewBox: '0 0 24 24'
            }, [
              React.createElement('path', {
                key: 'p',
                strokeLinecap: 'round',
                strokeLinejoin: 'round',
                strokeWidth: 2,
                d: 'M14 5l7 7m0 0l-7 7m7-7H3'
              })
            ])
      ])
    ]),

    // Footer helper note
    React.createElement('div', {
      key: 'footer-note',
      className: 'text-center mt-2 text-[11px] text-slate-500'
    }, 'Supports text and natural speech input with faster-whisper STT and piper TTS')
  ]);
}
