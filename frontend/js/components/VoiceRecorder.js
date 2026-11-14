import React, { useState, useEffect } from 'https://esm.sh/react@18';
import { recorder } from '../utils/audioUtils.js';

export default function VoiceRecorder({
  isRecording,
  onRecordingComplete,
  onCancel,
  isTranscribing
}) {
  const [seconds, setSeconds] = useState(0);

  useEffect(() => {
    let interval = null;
    if (isRecording) {
      setSeconds(0);
      interval = setInterval(() => {
        setSeconds(s => s + 1);
      }, 1000);
    } else {
      setSeconds(0);
    }
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [isRecording]);

  const formatTime = (totalSeconds) => {
    const mins = Math.floor(totalSeconds / 60);
    const secs = totalSeconds % 60;
    return `${mins < 10 ? '0' : ''}${mins}:${secs < 10 ? '0' : ''}${secs}`;
  };

  const handleStop = async () => {
    try {
      const audioFile = await recorder.stopRecording();
      onRecordingComplete(audioFile);
    } catch (err) {
      console.error('Failed to stop recording:', err);
      onCancel();
    }
  };

  const handleCancel = () => {
    recorder.cancelRecording();
    onCancel();
  };

  if (!isRecording && !isTranscribing) return null;

  return React.createElement('div', {
    className: 'mb-3 px-4 py-3 rounded-2xl bg-slate-900 border border-red-500/30 flex items-center justify-between shadow-xl shadow-red-950/20 animate-fade-in'
  }, [
    // Left: Pulsing Mic & Status
    React.createElement('div', { key: 'status', className: 'flex items-center gap-3' }, [
      // Pulsing red mic badge
      React.createElement('div', {
        key: 'mic-badge',
        className: `w-9 h-9 rounded-full flex items-center justify-center ${
          isTranscribing 
            ? 'bg-indigo-600 text-white animate-spin' 
            : 'bg-red-500 text-white voice-recording-active'
        }`
      }, [
        isTranscribing
          ? React.createElement('svg', {
              key: 'spin-icon',
              className: 'w-4 h-4',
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
              key: 'mic-icon',
              className: 'w-4 h-4',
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

      // Text status
      React.createElement('div', { key: 'info' }, [
        React.createElement('div', {
          key: 'status-txt',
          className: 'text-xs font-semibold text-white flex items-center gap-2'
        }, [
          isTranscribing ? 'Transcribing Audio with Whisper STT...' : 'Listening to your voice...',
          !isTranscribing && React.createElement('span', {
            key: 'timer',
            className: 'text-xs font-mono font-normal text-red-400 bg-red-950/50 px-2 py-0.5 rounded border border-red-800/40'
          }, formatTime(seconds))
        ]),
        React.createElement('p', {
          key: 'sub',
          className: 'text-[11px] text-slate-400'
        }, isTranscribing ? 'Processing neural speech transcription...' : 'Speak your question clearly in English or Urdu')
      ])
    ]),

    // Right: Action buttons (Done / Cancel)
    React.createElement('div', { key: 'actions', className: 'flex items-center gap-2' }, [
      !isTranscribing && React.createElement('button', {
        key: 'cancel-btn',
        onClick: handleCancel,
        className: 'px-3 py-1.5 rounded-lg text-xs font-medium text-slate-400 hover:text-white hover:bg-slate-800 transition'
      }, 'Cancel'),

      !isTranscribing && React.createElement('button', {
        key: 'done-btn',
        onClick: handleStop,
        className: 'px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white shadow-md shadow-emerald-600/20 flex items-center gap-1.5 transition'
      }, [
        React.createElement('svg', {
          key: 'check-icon',
          className: 'w-3.5 h-3.5',
          fill: 'none',
          stroke: 'currentColor',
          viewBox: '0 0 24 24'
        }, [
          React.createElement('path', {
            key: 'p',
            strokeLinecap: 'round',
            strokeLinejoin: 'round',
            strokeWidth: 2,
            d: 'M5 13l4 4L19 7'
          })
        ]),
        'Finish & Send'
      ])
    ])
  ]);
}
