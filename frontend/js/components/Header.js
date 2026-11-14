import React from 'https://esm.sh/react@18';

export default function Header({
  backendStatus,
  autoSpeak,
  onToggleAutoSpeak,
  onToggleSidebar,
  sidebarOpen,
  onNewChat
}) {
  const isOnline = backendStatus?.status === 'ok';

  return React.createElement('header', {
    className: 'h-16 border-b border-slate-800 bg-slate-900/90 backdrop-blur px-4 md:px-6 flex items-center justify-between z-20 shrink-0'
  }, [
    // Left: Mobile toggle + Logo & Title
    React.createElement('div', { key: 'left', className: 'flex items-center gap-3' }, [
      // Mobile hamburger
      React.createElement('button', {
        key: 'toggle-btn',
        onClick: onToggleSidebar,
        className: 'md:hidden p-2 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition',
        title: 'Toggle Sidebar'
      }, [
        React.createElement('svg', {
          key: 'icon',
          className: 'w-5 h-5',
          fill: 'none',
          stroke: 'currentColor',
          viewBox: '0 0 24 24'
        }, [
          React.createElement('path', {
            key: 'path',
            strokeLinecap: 'round',
            strokeLinejoin: 'round',
            strokeWidth: 2,
            d: sidebarOpen ? 'M6 18L18 6M6 6l12 12' : 'M4 6h16M4 12h16M4 18h16'
          })
        ])
      ]),

      // Brand Icon + Title
      React.createElement('div', { key: 'brand', className: 'flex items-center gap-2.5' }, [
        React.createElement('div', {
          key: 'logo',
          className: 'w-9 h-9 rounded-xl bg-gradient-to-tr from-indigo-600 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/20'
        }, [
          React.createElement('svg', {
            key: 'logo-icon',
            className: 'w-5 h-5 text-white',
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
        React.createElement('div', { key: 'title-box', className: 'hidden sm:block' }, [
          React.createElement('h1', {
            key: 'title',
            className: 'text-sm font-semibold text-white tracking-wide flex items-center gap-2'
          }, [
            'MCP AI Voice & Chat',
            React.createElement('span', {
              key: 'badge',
              className: 'text-[10px] font-mono uppercase bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 px-1.5 py-0.5 rounded'
            }, 'RAG + Voice')
          ]),
          React.createElement('p', {
            key: 'sub',
            className: 'text-xs text-slate-400'
          }, 'Model Context Protocol Technical Assistant')
        ])
      ])
    ]),

    // Right: Backend Status Indicator + Auto-Voice Toggle + New Chat Button
    React.createElement('div', { key: 'right', className: 'flex items-center gap-2 sm:gap-3' }, [
      // Backend status pill
      React.createElement('div', {
        key: 'status',
        className: `hidden lg:flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${
          isOnline 
            ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30' 
            : 'bg-amber-500/10 text-amber-400 border-amber-500/30'
        }`,
        title: isOnline ? 'Backend connected & healthy' : 'Backend offline or connecting...'
      }, [
        React.createElement('span', {
          key: 'dot',
          className: `w-2 h-2 rounded-full ${isOnline ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'}`
        }),
        isOnline ? 'FastAPI Connected' : 'Checking Backend...'
      ]),

      // Auto Voice toggle button
      React.createElement('button', {
        key: 'auto-voice-toggle',
        onClick: onToggleAutoSpeak,
        className: `flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition-all ${
          autoSpeak
            ? 'bg-indigo-600/20 text-indigo-300 border-indigo-500/40 shadow-sm shadow-indigo-500/10'
            : 'bg-slate-800 text-slate-400 border-slate-700 hover:text-slate-200'
        }`,
        title: autoSpeak ? 'Auto-Voice Enabled: Agent will speak responses automatically' : 'Auto-Voice Muted: Click to auto-speak agent responses'
      }, [
        React.createElement('svg', {
          key: 'speaker-icon',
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
            d: autoSpeak 
              ? 'M15.536 8.464a5 5 0 010 7.072m2.828-9.9a9 9 0 010 12.728M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z'
              : 'M5.586 15H4a1 1 0 01-1-1v-4a1 1 0 011-1h1.586l4.707-4.707C10.923 3.663 12 4.109 12 5v14c0 .891-1.077 1.337-1.707.707L5.586 15z M17 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2'
          })
        ]),
        React.createElement('span', { key: 'label', className: 'hidden sm:inline' }, 
          autoSpeak ? 'Auto Voice: ON' : 'Auto Voice: OFF'
        )
      ]),

      // New Chat Quick Button
      React.createElement('button', {
        key: 'new-btn',
        onClick: onNewChat,
        className: 'flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white transition shadow-md shadow-indigo-600/20'
      }, [
        React.createElement('svg', {
          key: 'icon',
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
            d: 'M12 4v16m8-8H4'
          })
        ]),
        React.createElement('span', { key: 't', className: 'hidden sm:inline' }, 'New Chat')
      ])
    ])
  ]);
}
