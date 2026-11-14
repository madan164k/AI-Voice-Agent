import React, { useEffect, useRef } from 'https://esm.sh/react@18';
import MessageItem from './MessageItem.js';

const PROMPT_SUGGESTIONS = [
  {
    title: 'What is MCP?',
    query: 'What is the Model Context Protocol (MCP) and what problem does it solve?'
  },
  {
    title: 'MCP Server vs Client',
    query: 'Explain the difference between an MCP Client and an MCP Server with examples.'
  },
  {
    title: 'Tools & Resources',
    query: 'How are Tools and Resources defined and exposed in MCP?'
  },
  {
    title: 'JSON-RPC Protocol',
    query: 'What message format and transport does MCP use for communication?'
  }
];

export default function ChatArea({
  messages,
  isLoading,
  onSelectSuggestion,
  autoSpeak
}) {
  const bottomRef = useRef(null);

  // Auto-scroll on new message
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  // Find latest agent message to trigger auto-play if enabled
  const latestAgentIdx = messages
    ? [...messages].reverse().findIndex(m => m.sender === 'agent')
    : -1;
  const latestAgentIndexInOriginal = latestAgentIdx !== -1 ? (messages.length - 1 - latestAgentIdx) : -1;

  return React.createElement('div', {
    className: 'flex-1 overflow-y-auto px-4 md:px-8 py-6'
  }, [
    React.createElement('div', {
      key: 'inner-container',
      className: 'max-w-4xl mx-auto'
    }, [
      // Empty state
      messages.length === 0
        ? React.createElement('div', {
            key: 'empty-state',
            className: 'min-h-[55vh] flex flex-col items-center justify-center text-center px-4'
          }, [
            React.createElement('div', {
              key: 'hero-icon',
              className: 'w-16 h-16 rounded-3xl bg-indigo-600/10 border border-indigo-500/20 flex items-center justify-center text-indigo-400 mb-5 shadow-inner'
            }, [
              React.createElement('svg', {
                key: 'icon',
                className: 'w-8 h-8',
                fill: 'none',
                stroke: 'currentColor',
                viewBox: '0 0 24 24'
              }, [
                React.createElement('path', {
                  key: 'p',
                  strokeLinecap: 'round',
                  strokeLinejoin: 'round',
                  strokeWidth: 1.5,
                  d: 'M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 100-6 3 3 0 000 6z'
                })
              ])
            ]),

            React.createElement('h2', {
              key: 'heading',
              className: 'text-2xl font-bold text-white mb-2 tracking-tight'
            }, 'How can I assist you with MCP today?'),

            React.createElement('p', {
              key: 'desc',
              className: 'text-sm text-slate-400 max-w-md mb-8'
            }, 'Ask technical questions about the Model Context Protocol using voice or text. Answers are grounded in the documentation context with neural voice playback.'),

            // Prompt suggestions cards
            React.createElement('div', {
              key: 'suggestions',
              className: 'grid grid-cols-1 sm:grid-cols-2 gap-3 w-full max-w-xl text-left'
            }, PROMPT_SUGGESTIONS.map((item, idx) => React.createElement('button', {
              key: idx,
              onClick: () => onSelectSuggestion(item.query),
              className: 'p-3.5 rounded-xl bg-slate-900/80 hover:bg-slate-800/80 border border-slate-800 hover:border-indigo-500/40 transition group'
            }, [
              React.createElement('div', {
                key: 't',
                className: 'text-xs font-semibold text-slate-200 group-hover:text-indigo-300 flex items-center justify-between mb-1'
              }, [
                item.title,
                React.createElement('span', { key: 'arrow', className: 'text-slate-500 group-hover:text-indigo-400' }, '→')
              ]),
              React.createElement('p', {
                key: 'q',
                className: 'text-[11px] text-slate-400 line-clamp-2'
              }, item.query)
            ])))
          ])
        : // Message list
          messages.map((msg, index) => React.createElement(MessageItem, {
            key: msg.id || index,
            message: msg,
            autoSpeak: autoSpeak,
            isLatestAgentMessage: index === latestAgentIndexInOriginal
          })),

      // Loading / Thinking indicator
      isLoading && React.createElement('div', {
        key: 'thinking-indicator',
        className: 'flex items-center gap-3 my-4'
      }, [
        React.createElement('div', {
          key: 'avatar',
          className: 'w-8 h-8 rounded-xl bg-indigo-600/30 border border-indigo-500/40 flex items-center justify-center text-indigo-400 shrink-0'
        }, [
          React.createElement('svg', {
            key: 'icon',
            className: 'w-4 h-4 animate-spin',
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
        ]),

        React.createElement('div', {
          key: 'bubble',
          className: 'bg-slate-900 border border-slate-800 rounded-2xl rounded-bl-sm px-4 py-3 text-xs text-slate-400 flex items-center gap-2'
        }, [
          React.createElement('span', { key: 'txt' }, 'Retrieving documentation & generating response...'),
          React.createElement('span', { key: 'dots', className: 'inline-flex gap-1' }, [
            React.createElement('span', { key: 'd1', className: 'w-1.5 h-1.5 rounded-full bg-indigo-400 animate-bounce', style: { animationDelay: '0ms' } }),
            React.createElement('span', { key: 'd2', className: 'w-1.5 h-1.5 rounded-full bg-indigo-400 animate-bounce', style: { animationDelay: '150ms' } }),
            React.createElement('span', { key: 'd3', className: 'w-1.5 h-1.5 rounded-full bg-indigo-400 animate-bounce', style: { animationDelay: '300ms' } })
          ])
        ])
      ]),

      // Scroll anchor
      React.createElement('div', { key: 'bottom', ref: bottomRef })
    ])
  ]);
}
