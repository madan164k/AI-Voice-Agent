import React, { useState, useEffect, useRef } from 'https://esm.sh/react@18';
import { synthesizeSpeech } from '../services/audioService.js';
import { speakWithBrowser, stopSpeaking } from '../utils/audioUtils.js';

export default function AudioPlayer({
  text,
  audioUrl: initialAudioUrl,
  autoPlay = false,
  onPlayStateChange
}) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [isLoadingAudio, setIsLoadingAudio] = useState(false);
  const [audioUrl, setAudioUrl] = useState(initialAudioUrl || null);
  const audioRef = useRef(null);

  // Auto-play when newly mounted if autoPlay is true
  useEffect(() => {
    if (autoPlay && text) {
      handlePlay();
    }
    return () => {
      stopPlayback();
    };
  }, []);

  const stopPlayback = () => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
    }
    stopSpeaking();
    setIsPlaying(false);
    if (onPlayStateChange) onPlayStateChange(false);
  };

  const handlePlay = async () => {
    if (isPlaying) {
      stopPlayback();
      return;
    }

    setIsPlaying(true);
    if (onPlayStateChange) onPlayStateChange(true);

    // If we already have audio URL from Piper TTS
    if (audioUrl) {
      if (!audioRef.current) {
        audioRef.current = new Audio(audioUrl);
        audioRef.current.onended = () => {
          setIsPlaying(false);
          if (onPlayStateChange) onPlayStateChange(false);
        };
        audioRef.current.onerror = () => {
          console.warn('Audio element error, falling back to Web Speech API');
          fallbackToBrowser();
        };
      }
      try {
        await audioRef.current.play();
        return;
      } catch (e) {
        console.warn('Playback error:', e);
      }
    }

    // Try fetching synthesized speech from backend Piper TTS
    setIsLoadingAudio(true);
    try {
      const res = await synthesizeSpeech(text);
      setAudioUrl(res.audioUrl);
      setIsLoadingAudio(false);

      audioRef.current = new Audio(res.audioUrl);
      audioRef.current.onended = () => {
        setIsPlaying(false);
        if (onPlayStateChange) onPlayStateChange(false);
      };
      audioRef.current.onerror = () => fallbackToBrowser();
      await audioRef.current.play();
    } catch (err) {
      console.warn('Backend Piper TTS unavailable, falling back to Browser Web Speech API:', err.message);
      setIsLoadingAudio(false);
      fallbackToBrowser();
    }
  };

  const fallbackToBrowser = () => {
    speakWithBrowser(text, () => {
      setIsPlaying(false);
      if (onPlayStateChange) onPlayStateChange(false);
    });
  };

  return React.createElement('div', {
    className: 'inline-flex items-center gap-2 mt-2 pt-2 border-t border-slate-700/40 text-xs'
  }, [
    React.createElement('button', {
      key: 'play-btn',
      onClick: handlePlay,
      disabled: isLoadingAudio,
      className: `flex items-center gap-1.5 px-2.5 py-1 rounded-md transition font-medium border ${
        isPlaying
          ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40'
          : 'bg-slate-800 hover:bg-slate-700 text-slate-300 border-slate-700'
      }`,
      title: isPlaying ? 'Pause Agent Voice' : 'Listen to Agent Voice'
    }, [
      isLoadingAudio
        ? React.createElement('svg', {
            key: 'spin',
            className: 'w-3.5 h-3.5 animate-spin text-indigo-400',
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
        : isPlaying
          ? React.createElement('svg', {
              key: 'pause-icon',
              className: 'w-3.5 h-3.5 text-emerald-400',
              fill: 'none',
              stroke: 'currentColor',
              viewBox: '0 0 24 24'
            }, [
              React.createElement('path', {
                key: 'p',
                strokeLinecap: 'round',
                strokeLinejoin: 'round',
                strokeWidth: 2,
                d: 'M10 9v6m4-6v6'
              })
            ])
          : React.createElement('svg', {
              key: 'speaker-icon',
              className: 'w-3.5 h-3.5 text-slate-400',
              fill: 'none',
              stroke: 'currentColor',
              viewBox: '0 0 24 24'
            }, [
              React.createElement('path', {
                key: 'p',
                strokeLinecap: 'round',
                strokeLinejoin: 'round',
                strokeWidth: 2,
                d: 'M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z'
              })
            ]),

      React.createElement('span', { key: 'txt' },
        isLoadingAudio ? 'Synthesizing Voice...' : isPlaying ? 'Pause Voice' : 'Listen'
      )
    ]),

    // Animated Soundwave bars while playing
    isPlaying && React.createElement('div', {
      key: 'wave',
      className: 'flex items-center gap-0.5 h-4 px-1.5'
    }, [
      React.createElement('span', { key: 'w1', className: 'wave-bar' }),
      React.createElement('span', { key: 'w2', className: 'wave-bar' }),
      React.createElement('span', { key: 'w3', className: 'wave-bar' }),
      React.createElement('span', { key: 'w4', className: 'wave-bar' }),
      React.createElement('span', { key: 'w5', className: 'wave-bar' })
    ])
  ]);
}
