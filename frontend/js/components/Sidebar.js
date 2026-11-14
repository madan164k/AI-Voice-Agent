import React, { useState } from 'https://esm.sh/react@18';

export default function Sidebar({
  sessions,
  activeSessionId,
  onSelectSession,
  onNewChat,
  onDeleteSession,
  isOpen,
  onClose
}) {
  const [searchQuery, setSearchQuery] = useState('');

  const filteredSessions = sessions.filter(session => {
    if (!searchQuery.trim()) return true;
    return session.title.toLowerCase().includes(searchQuery.toLowerCase());
  });

  return React.createElement(React.Fragment, null, [
    // Mobile backdrop
    isOpen && React.createElement('div', {
      key: 'backdrop',
      onClick: onClose,
      className: 'fixed inset-0 bg-black/60 backdrop-blur-sm z-30 md:hidden transition-opacity'
    }),

    // Sidebar Container
    React.createElement('aside', {
      key: 'sidebar',
      className: `fixed md:static inset-y-0 left-0 z-40 w-72 bg-slate-950 border-r border-slate-800 flex flex-col transition-transform duration-200 ease-in-out ${
        isOpen ? 'translate-x-0' : '-translate-x-full md:translate-x-0'
      }`
    }, [
      // Top: New Chat Button & Search
      React.createElement('div', { key: 'top-bar', className: 'p-3.5 border-b border-slate-800 space-y-2.5' }, [
        React.createElement('button', {
          key: 'new-chat',
          onClick: () => {
            onNewChat();
            if (window.innerWidth < 768) onClose();
          },
          className: 'w-full py-2.5 px-3 rounded-xl bg-slate-900 hover:bg-slate-800/90 text-slate-100 border border-slate-700/60 font-medium text-xs flex items-center justify-between transition-all group'
        }, [
          React.createElement('span', { key: 'label', className: 'flex items-center gap-2' }, [
            React.createElement('svg', {
              key: 'plus-icon',
              className: 'w-4 h-4 text-indigo-400 group-hover:rotate-90 transition-transform duration-200',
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
            'New Conversation'
          ]),
          React.createElement('kbd', {
            key: 'shortcut',
            className: 'text-[10px] text-slate-500 font-mono bg-slate-800 px-1.5 py-0.5 rounded border border-slate-700'
          }, 'Ctrl+K')
        ]),

        // Search Input
        React.createElement('div', { key: 'search', className: 'relative' }, [
          React.createElement('input', {
            key: 'input',
            type: 'text',
            value: searchQuery,
            onChange: (e) => setSearchQuery(e.target.value),
            placeholder: 'Search past questions...',
            className: 'w-full bg-slate-900 text-slate-200 placeholder-slate-500 text-xs rounded-lg pl-8 pr-3 py-1.5 border border-slate-800 focus:outline-none focus:border-indigo-500/50'
          }),
          React.createElement('svg', {
            key: 'search-icon',
            className: 'w-3.5 h-3.5 text-slate-500 absolute left-2.5 top-2.5',
            fill: 'none',
            stroke: 'currentColor',
            viewBox: '0 0 24 24'
          }, [
            React.createElement('path', {
              key: 'p',
              strokeLinecap: 'round',
              strokeLinejoin: 'round',
              strokeWidth: 2,
              d: 'M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z'
            })
          ])
        ])
      ]),

      // Middle: History List
      React.createElement('div', {
        key: 'list',
        className: 'flex-1 overflow-y-auto px-2 py-3 space-y-1'
      }, [
        React.createElement('div', {
          key: 'heading',
          className: 'px-2 py-1 text-[11px] font-semibold uppercase tracking-wider text-slate-500 flex items-center justify-between'
        }, [
          React.createElement('span', { key: 'txt' }, 'Chat History'),
          React.createElement('span', {
            key: 'count',
            className: 'text-[10px] bg-slate-900 text-slate-400 px-1.5 py-0.2 rounded'
          }, filteredSessions.length)
        ]),

        filteredSessions.length === 0
          ? React.createElement('div', {
              key: 'empty',
              className: 'p-4 text-center text-xs text-slate-500 italic'
            }, searchQuery ? 'No questions match your search.' : 'No conversations yet. Start asking a question!')
          : filteredSessions.map(session => {
              const isActive = session.id === activeSessionId;
              const messageCount = session.messages ? session.messages.length : 0;

              return React.createElement('div', {
                key: session.id,
                onClick: () => {
                  onSelectSession(session.id);
                  if (window.innerWidth < 768) onClose();
                },
                className: `group relative flex items-center justify-between px-3 py-2.5 rounded-xl cursor-pointer text-xs transition-all ${
                  isActive
                    ? 'bg-indigo-600/15 text-indigo-200 border border-indigo-500/30 font-medium'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900/80 border border-transparent'
                }`
              }, [
                // Icon + Title
                React.createElement('div', {
                  key: 'content',
                  className: 'flex items-center gap-2.5 min-w-0 pr-6'
                }, [
                  React.createElement('svg', {
                    key: 'chat-icon',
                    className: `w-4 h-4 shrink-0 ${isActive ? 'text-indigo-400' : 'text-slate-500 group-hover:text-slate-400'}`,
                    fill: 'none',
                    stroke: 'currentColor',
                    viewBox: '0 0 24 24'
                  }, [
                    React.createElement('path', {
                      key: 'p',
                      strokeLinecap: 'round',
                      strokeLinejoin: 'round',
                      strokeWidth: 2,
                      d: 'M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z'
                    })
                  ]),
                  React.createElement('span', {
                    key: 'title',
                    className: 'truncate block',
                    title: session.title
                  }, session.title)
                ]),

                // Hover Delete Action
                React.createElement('button', {
                  key: 'delete-btn',
                  onClick: (e) => {
                    e.stopPropagation();
                    if (confirm(`Delete conversation: "${session.title}"?`)) {
                      onDeleteSession(session.id);
                    }
                  },
                  className: 'opacity-0 group-hover:opacity-100 hover:text-red-400 text-slate-500 p-1 rounded transition absolute right-2',
                  title: 'Delete this chat'
                }, [
                  React.createElement('svg', {
                    key: 'trash-icon',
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
                      d: 'M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16'
                    })
                  ])
                ])
              ]);
            })
      ]),

      // Bottom: Settings or Info
      React.createElement('div', {
        key: 'bottom',
        className: 'p-3 border-t border-slate-800 text-[11px] text-slate-500 flex items-center justify-between bg-slate-950/60'
      }, [
        React.createElement('span', { key: 'kb' }, 'Knowledge: MCP Course'),
        React.createElement('span', {
          key: 'mode',
          className: 'text-indigo-400 font-mono text-[10px]'
        }, 'v1.0')
      ])
    ])
  ]);
}
