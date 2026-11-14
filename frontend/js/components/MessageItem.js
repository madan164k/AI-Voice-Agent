import React, { useState } from 'https://esm.sh/react@18';
import AudioPlayer from './AudioPlayer.js';

/**
 * SECURITY: Strict DOMPurify config — Layer 5 XSS Prevention.
 * Only allows safe presentational tags. All event handlers, hrefs, srcs blocked.
 */
const DOMPURIFY_CONFIG = {
  ALLOWED_TAGS: [
    'p', 'br', 'strong', 'em', 'b', 'i', 'code', 'pre',
    'ul', 'ol', 'li', 'blockquote', 'h1', 'h2', 'h3', 'h4',
    'table', 'thead', 'tbody', 'tr', 'th', 'td', 'hr', 'span'
  ],
  ALLOWED_ATTR: ['class'],          // Only class attribute allowed — no href, no src, no on*
  FORBID_TAGS: ['script', 'style', 'iframe', 'form', 'input', 'button', 'a', 'img', 'svg', 'object'],
  FORBID_ATTR: [
    'onerror', 'onload', 'onclick', 'onmouseover', 'onfocus', 'onblur',
    'href', 'src', 'action', 'formaction', 'data', 'xlink:href'
  ],
  FORCE_BODY: true,
  RETURN_DOM_FRAGMENT: false,
};

/**
 * Render markdown safely with strict XSS protection.
 * Falls back to plain-text escaping if libraries are unavailable.
 */
function renderMarkdownContent(text) {
  if (!text) return '';

  // Require DOMPurify to be loaded — never render unsanitized HTML
  if (!window.DOMPurify) {
    console.warn('[SECURITY] DOMPurify not loaded — rendering as plain text');
    return text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/\n/g, '<br/>');
  }

  let html;
  if (window.marked) {
    // Parse markdown then sanitize with strict config
    html = window.DOMPurify.sanitize(window.marked.parse(text), DOMPURIFY_CONFIG);
  } else {
    // No marked — do safe basic formatting then sanitize
    let escaped = text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
    escaped = escaped.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>');
    escaped = escaped.replace(/`([^`]+)`/g, '<code>$1</code>');
    escaped = escaped.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    escaped = escaped.replace(/\*([^*]+)\*/g, '<em>$1</em>');
    escaped = escaped.replace(/\n/g, '<br/>');
    html = window.DOMPurify.sanitize(escaped, DOMPURIFY_CONFIG);
  }

  return html;
}

export default function MessageItem({
  message,
  autoSpeak,
  isLatestAgentMessage
}) {
  const [showSources, setShowSources] = useState(false);
  const [copied, setCopied] = useState(false);
  const isUser = message.sender === 'user';

  const copyToClipboard = () => {
    navigator.clipboard.writeText(message.text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return React.createElement('div', {
    className: `flex gap-3 my-4 ${isUser ? 'justify-end' : 'justify-start'}`
  }, [
    // Left Avatar for Assistant
    !isUser && React.createElement('div', {
      key: 'agent-avatar',
      className: 'w-8 h-8 rounded-xl bg-gradient-to-tr from-indigo-600 to-purple-600 flex items-center justify-center text-white shrink-0 shadow-md shadow-indigo-600/20 mt-1'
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
          d: 'M13 10V3L4 14h7v7l9-11h-7z'
        })
      ])
    ]),

    // Message Bubble
    React.createElement('div', {
      key: 'bubble',
      className: `max-w-[85%] md:max-w-[75%] rounded-2xl p-4 shadow-sm relative group ${
        isUser
          ? 'bg-indigo-600 text-white rounded-br-sm'
          : 'bg-slate-900 border border-slate-800 text-slate-200 rounded-bl-sm'
      }`
    }, [
      // Top row: Sender name & timestamp + Copy
      React.createElement('div', {
        key: 'meta',
        className: `flex items-center justify-between text-[11px] mb-1.5 ${isUser ? 'text-indigo-200' : 'text-slate-400'}`
      }, [
        React.createElement('span', { key: 'sender', className: 'font-semibold' },
          isUser ? 'You' : 'MCP Agent'
        ),
        React.createElement('div', { key: 'actions', className: 'flex items-center gap-2' }, [
          message.timestamp && React.createElement('span', { key: 'time' },
            new Date(message.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
          ),
          React.createElement('button', {
            key: 'copy-btn',
            onClick: copyToClipboard,
            className: 'opacity-0 group-hover:opacity-100 hover:text-white transition p-0.5',
            title: 'Copy text'
          }, copied ? 'Copied!' : 'Copy')
        ])
      ]),

      // Main Message Content (Markdown formatted)
      isUser
        ? React.createElement('div', {
            key: 'user-txt',
            className: 'text-sm whitespace-pre-wrap leading-relaxed'
          }, message.text)
        : React.createElement('div', {
            key: 'agent-txt',
            className: 'text-sm leading-relaxed markdown-body',
            dangerouslySetInnerHTML: { __html: renderMarkdownContent(message.text) }
          }),

      // RAG Sources Accordion (If available)
      !isUser && message.sources && message.sources.length > 0 && React.createElement('div', {
        key: 'sources-container',
        className: 'mt-3 pt-2.5 border-t border-slate-800/80 text-xs'
      }, [
        React.createElement('button', {
          key: 'toggle-sources',
          onClick: () => setShowSources(!showSources),
          className: 'flex items-center gap-1.5 text-indigo-400 hover:text-indigo-300 font-medium'
        }, [
          React.createElement('svg', {
            key: 'book-icon',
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
              d: 'M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253'
            })
          ]),
          `${message.sources.length} Context Sources Consulted`,
          React.createElement('span', { key: 'arrow', className: 'text-[10px]' }, showSources ? '▲' : '▼')
        ]),

        showSources && React.createElement('div', {
          key: 'sources-list',
          className: 'mt-2 space-y-1.5'
        }, message.sources.map((src, idx) => React.createElement('div', {
          key: idx,
          className: 'p-2 rounded bg-slate-950/70 border border-slate-800 text-[11px] text-slate-300'
        }, [
          React.createElement('div', { key: 'hdr', className: 'font-mono text-indigo-300 flex justify-between' }, [
            React.createElement('span', { key: 'src' }, src.source || 'Doc Chunks'),
            src.score && React.createElement('span', { key: 'sc', className: 'text-slate-400' }, `Score: ${(src.score * 100).toFixed(0)}%`)
          ]),
          src.breadcrumb && React.createElement('div', { key: 'bc', className: 'text-[10px] text-slate-400' }, src.breadcrumb),
          src.snippet && React.createElement('div', { key: 'snip', className: 'mt-1 text-slate-400 italic line-clamp-2' }, `"${src.snippet}"`)
        ])))
      ]),

      // Audio Voice Player for Agent's response
      !isUser && React.createElement(AudioPlayer, {
        key: 'audio-player',
        text: message.text,
        audioUrl: message.audioUrl,
        autoPlay: autoSpeak && isLatestAgentMessage
      })
    ]),

    // Right Avatar for User
    isUser && React.createElement('div', {
      key: 'user-avatar',
      className: 'w-8 h-8 rounded-xl bg-slate-800 border border-slate-700 flex items-center justify-center text-slate-200 shrink-0 mt-1'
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
          d: 'M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z'
        })
      ])
    ])
  ]);
}
