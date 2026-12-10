import React, { useEffect, useRef, useState } from 'react';
import katex from 'katex';
import 'katex/dist/katex.min.css';
import {
  FileText,
  FolderOpen,
  UploadCloud,
  Sparkles,
  Send,
  Trash2,
  AlertTriangle,
  CheckCircle2,
  BookOpen,
  Copy,
  Check,
  Loader2,
  X,
  ThumbsUp,
  ThumbsDown
} from 'lucide-react';

const SUPPORTED_EXTENSIONS = ['.pdf', '.pptx', '.ppt', '.docx', '.doc', '.txt', '.md', '.csv', '.json'];

function getGuestWorkspaceId() {
  let id = localStorage.getItem('careerpilot_rag_workspace');
  if (!id) {
    id = 'ws_' + Math.random().toString(36).slice(2, 10);
    localStorage.setItem('careerpilot_rag_workspace', id);
  }
  return id;
}

/** Polish LaTeX subscript/function syntax so expressions render cleanly in KaTeX. */
function preprocessLatex(expr) {
  return String(expr || '')
    .trim()
    .replace(
      /_\{(sin|cos|tan|log|ln|exp|min|max|avg|mean|std|sum|pred|actual|true|obs|train|test|val|eff|out|in)\}/gi,
      (_, label) => `_{\\mathrm{${label}}}`
    );
}

/** Check whether a single-dollar `$ ... $` span is genuine math (and not currency like `$100 and $200`). */
function isLikelyInlineMath(inner, nextChar) {
  if (!inner || inner.includes('\n')) return false;
  if (nextChar && /\d/.test(nextChar)) return false;
  const trimmed = inner.trim();
  if (!trimmed) return false;
  const hasStrongMathSyntax = /[\\^_{}=<>|]/.test(trimmed);
  if (/^\d/.test(trimmed) && !hasStrongMathSyntax) return false;
  if (inner !== trimmed && !hasStrongMathSyntax) return false;
  if (/\b(?:and|or|to|for|per|in|of|the|with|from|is|was)\b/i.test(trimmed) && !hasStrongMathSyntax) return false;
  return true;
}

function MathFormula({ expr, displayMode = false, inlineBlock = false, light = false }) {
  const html = katex.renderToString(preprocessLatex(expr), {
    displayMode,
    throwOnError: false,
    strict: false,
    trust: false,
  });

  if (displayMode && !inlineBlock) {
    return (
      <div
        className="notes-math-block"
        style={{
          color: light ? '#f8fafc' : '#0f172a',
          background: light ? 'rgba(255,255,255,0.08)' : '#ffffff',
          borderColor: light ? 'rgba(255,255,255,0.2)' : '#e2e8f0',
        }}
        dangerouslySetInnerHTML={{ __html: html }}
      />
    );
  }

  if (displayMode && inlineBlock) {
    return (
      <span
        className="notes-math-block"
        style={{
          display: 'block',
          color: light ? '#f8fafc' : '#0f172a',
          background: light ? 'rgba(255,255,255,0.08)' : '#ffffff',
          borderColor: light ? 'rgba(255,255,255,0.2)' : '#e2e8f0',
        }}
        dangerouslySetInnerHTML={{ __html: html }}
      />
    );
  }

  return (
    <span
      className="notes-math-inline"
      style={{ color: 'inherit' }}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}

/** Render inline math ($...$, \(...\), $$...$$, \[...\]), **bold**, *italic*, and `code` cleanly. */
function renderInlineFormatting(text, keyPrefix = 'fmt', opts = {}) {
  const { allowBold = true, allowItalic = true, light = false } = opts;
  const str = String(text || '');
  const parts = [];
  let buf = '';
  let key = 0;
  let i = 0;

  const flushText = () => {
    if (buf) {
      parts.push(buf);
      buf = '';
    }
  };

  while (i < str.length) {
    // Inline code `...` must run before math delimiters so backtick code never gets parsed as math
    if (str[i] === '`') {
      const end = str.indexOf('`', i + 1);
      if (end > i + 1) {
        flushText();
        parts.push(
          <code
            key={`${keyPrefix}-c-${key++}`}
            style={{
              background: light ? 'rgba(255,255,255,0.18)' : '#e2e8f0',
              color: light ? '#ffffff' : '#0f172a',
              padding: '1px 5px',
              borderRadius: '5px',
              fontSize: '0.84em',
              fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
            }}
          >
            {str.slice(i + 1, end)}
          </code>
        );
        i = end + 1;
        continue;
      }
    }

    // Escaped dollar sign \$ -> literal $
    if (str[i] === '\\' && str[i + 1] === '$') {
      buf += '$';
      i += 2;
      continue;
    }

    // Inline display math $$...$$
    if (str.startsWith('$$', i)) {
      const end = str.indexOf('$$', i + 2);
      if (end > i + 2) {
        const inner = str.slice(i + 2, end).trim();
        if (inner) {
          flushText();
          parts.push(
            <MathFormula key={`${keyPrefix}-dm-${key++}`} expr={inner} displayMode={true} inlineBlock={true} light={light} />
          );
          i = end + 2;
          continue;
        }
      }
    }

    // Display math \[...\]
    if (str.startsWith('\\[', i)) {
      const end = str.indexOf('\\]', i + 2);
      if (end > i + 2) {
        const inner = str.slice(i + 2, end).trim();
        if (inner) {
          flushText();
          parts.push(
            <MathFormula key={`${keyPrefix}-bm-${key++}`} expr={inner} displayMode={true} inlineBlock={true} light={light} />
          );
          i = end + 2;
          continue;
        }
      }
    }

    // Inline math \(...\)
    if (str.startsWith('\\(', i)) {
      const end = str.indexOf('\\)', i + 2);
      if (end > i + 2) {
        const inner = str.slice(i + 2, end).trim();
        if (inner) {
          flushText();
          parts.push(
            <MathFormula key={`${keyPrefix}-pm-${key++}`} expr={inner} displayMode={false} light={light} />
          );
          i = end + 2;
          continue;
        }
      }
    }

    // Inline math $...$
    if (str[i] === '$' && str[i + 1] !== '$') {
      let j = i + 1;
      while (j < str.length) {
        if (str[j] === '\\' && str[j + 1] === '$') {
          j += 2;
          continue;
        }
        if (str[j] === '$') break;
        j += 1;
      }
      if (j < str.length && str[j] === '$' && str[j + 1] !== '$') {
        const inner = str.slice(i + 1, j);
        if (isLikelyInlineMath(inner, str[j + 1])) {
          flushText();
          parts.push(
            <MathFormula key={`${keyPrefix}-im-${key++}`} expr={inner} displayMode={false} light={light} />
          );
          i = j + 1;
          continue;
        }
      }
    }

    // Bold **...**
    if (allowBold && str.startsWith('**', i)) {
      const end = str.indexOf('**', i + 2);
      if (end > i + 2) {
        const inner = str.slice(i + 2, end);
        flushText();
        parts.push(
          <strong key={`${keyPrefix}-b-${key++}`} style={{ fontWeight: 700, color: light ? '#ffffff' : '#0f172a' }}>
            {renderInlineFormatting(inner, `${keyPrefix}-bi-${key}`, { allowBold: false, allowItalic, light })}
          </strong>
        );
        i = end + 2;
        continue;
      }
    }

    // Italic *...*
    if (allowItalic && str[i] === '*' && str[i + 1] !== '*' && str[i + 1] !== ' ') {
      let end = -1;
      for (let k = i + 1; k < str.length; k += 1) {
        if (str[k] === '*' && str[k + 1] !== '*' && str[k - 1] !== ' ') {
          end = k;
          break;
        }
      }
      if (end > i + 1) {
        const inner = str.slice(i + 1, end);
        flushText();
        parts.push(
          <em key={`${keyPrefix}-it-${key++}`}>
            {renderInlineFormatting(inner, `${keyPrefix}-iti-${key}`, { allowBold, allowItalic: false, light })}
          </em>
        );
        i = end + 1;
        continue;
      }
    }

    buf += str[i];
    i += 1;
  }

  flushText();
  return parts;
}

/** Cleanly formats headings, math equations, code blocks, lists, and paragraphs from AI output. */
function FormattedStudyText({ content, light = false }) {
  if (!content) return null;
  const lines = String(content).replace(/\r\n/g, '\n').split('\n');
  const blocks = [];

  for (let idx = 0; idx < lines.length; idx += 1) {
    const rawLine = lines[idx];
    const line = rawLine.trim();
    const indent = (rawLine.match(/^(\s*)/) || ['', ''])[1].length;

    if (!line) {
      blocks.push(<div key={`sp-${idx}`} style={{ height: '6px' }} />);
      continue;
    }

    // Fenced code blocks ```...```
    if (line.startsWith('```')) {
      const codeLines = [];
      let endIdx = idx + 1;
      while (endIdx < lines.length && !lines[endIdx].trim().startsWith('```')) {
        codeLines.push(lines[endIdx]);
        endIdx += 1;
      }
      if (endIdx < lines.length) {
        blocks.push(
          <pre
            key={`pre-${idx}`}
            style={{
              margin: '8px 0',
              padding: '10px 12px',
              borderRadius: '10px',
              background: light ? 'rgba(15,23,42,0.7)' : '#0f172a',
              color: '#f8fafc',
              fontSize: '0.82rem',
              lineHeight: 1.5,
              overflowX: 'auto',
              fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
            }}
          >
            <code style={{ fontFamily: 'inherit' }}>{codeLines.join('\n')}</code>
          </pre>
        );
        idx = endIdx;
        continue;
      }
    }

    // Display math blocks $$...$$ or \[...\] (single-line or multi-line)
    if (line.startsWith('$$') || line.startsWith('\\[')) {
      const closeDelim = line.startsWith('$$') ? '$$' : '\\]';
      if (line.length > 4 && line.endsWith(closeDelim)) {
        const expr = line.slice(2, -2).trim();
        if (expr) {
          blocks.push(<MathFormula key={`dm-${idx}`} expr={expr} displayMode={true} light={light} />);
          continue;
        }
      } else {
        const exprLines = [line.slice(2).trim()];
        let endIdx = idx + 1;
        while (endIdx < lines.length) {
          const cur = lines[endIdx].trim();
          if (cur.endsWith(closeDelim)) {
            exprLines.push(cur.slice(0, -closeDelim.length).trim());
            break;
          }
          exprLines.push(lines[endIdx]);
          endIdx += 1;
        }
        if (endIdx < lines.length) {
          const expr = exprLines.filter(Boolean).join('\n').trim();
          if (expr) {
            blocks.push(<MathFormula key={`dm-${idx}`} expr={expr} displayMode={true} light={light} />);
            idx = endIdx;
            continue;
          }
        }
      }
    }

    // Headings (#, ##, ###, ####)
    const headingMatch = line.match(/^(#{1,4})\s+(.+)$/);
    if (headingMatch) {
      const level = headingMatch[1].length;
      const title = headingMatch[2].replace(/\*\*/g, '');
      blocks.push(
        <h4
          key={`h-${idx}`}
          style={{
            margin: idx === 0 ? '0 0 8px 0' : '14px 0 6px 0',
            fontSize: level <= 2 ? '1.02rem' : '0.94rem',
            fontWeight: 800,
            color: light ? '#ffffff' : '#1e3a8a',
            borderBottom: light ? 'none' : '1px solid #e2e8f0',
            paddingBottom: light ? 0 : '4px',
          }}
        >
          {renderInlineFormatting(title, `h-${idx}`, { allowBold: false, light })}
        </h4>
      );
      continue;
    }

    // Numbered list item (1. ...)
    const numMatch = line.match(/^(\d+)[.)]\s+(.+)$/);
    if (numMatch) {
      blocks.push(
        <div
          key={`num-${idx}`}
          style={{
            display: 'flex',
            alignItems: 'flex-start',
            gap: '8px',
            marginBottom: '6px',
            paddingLeft: indent >= 2 ? '20px' : '4px',
            fontSize: '0.89rem',
            lineHeight: 1.6,
            color: light ? '#ffffff' : '#1e293b',
          }}
        >
          <span style={{ fontWeight: 800, color: light ? '#93c5fd' : '#2563eb', minWidth: '20px' }}>
            {numMatch[1]}.
          </span>
          <div style={{ flex: 1 }}>{renderInlineFormatting(numMatch[2], `n-${idx}`, { light })}</div>
        </div>
      );
      continue;
    }

    // Bullet list item (- ... or * ... or • ...)
    const bulletMatch = line.match(/^[-*•]\s+(.+)$/);
    if (bulletMatch) {
      blocks.push(
        <div
          key={`bul-${idx}`}
          style={{
            display: 'flex',
            alignItems: 'flex-start',
            gap: '8px',
            marginBottom: '5px',
            paddingLeft: indent >= 2 ? '22px' : '6px',
            fontSize: '0.89rem',
            lineHeight: 1.6,
            color: light ? '#ffffff' : '#1e293b',
          }}
        >
          <span style={{ color: light ? '#93c5fd' : '#2563eb', fontWeight: 800, marginTop: '1px' }}>•</span>
          <div style={{ flex: 1 }}>{renderInlineFormatting(bulletMatch[1], `b-${idx}`, { light })}</div>
        </div>
      );
      continue;
    }

    // Normal paragraph line
    blocks.push(
      <p
        key={`p-${idx}`}
        style={{
          margin: '0 0 6px 0',
          fontSize: '0.89rem',
          lineHeight: 1.65,
          color: light ? '#ffffff' : '#1e293b',
        }}
      >
        {renderInlineFormatting(line, `p-${idx}`, { light })}
      </p>
    );
  }

  return <div style={{ wordBreak: 'break-word' }}>{blocks}</div>;
}

export default function NotesRagTab({ user }) {
  const fileInputRef = useRef(null);
  const folderInputRef = useRef(null);
  const chatEndRef = useRef(null);

  const [workspaceId] = useState(() => (user?.id ? `user_${user.id}` : getGuestWorkspaceId()));
  const [status, setStatus] = useState({ total_files: 0, total_chunks: 0, files: [] });
  const [rlStats, setRlStats] = useState({ positive_count: 0, negative_count: 0, total_feedback: 0 });

  const [selectedSource, setSelectedSource] = useState('');
  const [mode, setMode] = useState('qa'); // 'qa' | 'summary'
  const [isUploading, setIsUploading] = useState(false);
  const [uploadNotice, setUploadNotice] = useState(null);

  // Q&A State
  const [question, setQuestion] = useState('');
  const [isAsking, setIsAsking] = useState(false);
  const [messages, setMessages] = useState([]);

  // Summarization State
  const [summaryStyle, setSummaryStyle] = useState('structured');
  const [isSummarizing, setIsSummarizing] = useState(false);
  const [summaryResult, setSummaryResult] = useState(null);
  const [copiedSummary, setCopiedSummary] = useState(false);

  const fetchStatus = async () => {
    try {
      const res = await fetch(`/api/notes-rag/status?workspace_id=${encodeURIComponent(workspaceId)}`, {
        credentials: 'include',
      });
      const data = await res.json();
      if (data.success) {
        setStatus(data.status || { total_files: 0, total_chunks: 0, files: [] });
        if (data.rl_stats) setRlStats(data.rl_stats);
      }
    } catch (err) {
      console.error('Failed to fetch notes status:', err);
    }
  };

  useEffect(() => {
    fetchStatus();
  }, [workspaceId]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isAsking]);

  const handleUploadFiles = async (fileList) => {
    const rawFiles = Array.from(fileList || []);
    const validFiles = rawFiles.filter((f) => {
      const lower = f.name.toLowerCase();
      return SUPPORTED_EXTENSIONS.some((ext) => lower.endsWith(ext));
    });

    if (validFiles.length === 0) {
      setUploadNotice({
        type: 'error',
        text: 'No supported files found. Upload PDF, PPTX, DOCX, TXT, or Markdown notes.',
      });
      return;
    }

    setIsUploading(true);
    setUploadNotice(null);

    try {
      const formData = new FormData();
      formData.append('workspace_id', workspaceId);
      validFiles.forEach((f) => {
        formData.append('files', f);
        formData.append('paths', f.webkitRelativePath || f.name);
      });

      const res = await fetch('/api/notes-rag/upload', {
        method: 'POST',
        credentials: 'include',
        body: formData,
      });
      const data = await res.json();
      if (data.success) {
        setStatus(data.status);
        setUploadNotice({
          type: 'success',
          text: `Ready! Added ${data.processed_files?.length || 0} document(s) to your study workspace.`,
        });
      } else {
        setUploadNotice({ type: 'error', text: data.error || 'Could not process the uploaded file(s).' });
      }
    } catch (err) {
      setUploadNotice({ type: 'error', text: err.message || 'Network error while uploading.' });
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
      if (folderInputRef.current) folderInputRef.current.value = '';
    }
  };

  const handleClear = async (sourceName = null) => {
    try {
      const res = await fetch('/api/notes-rag/clear', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ workspace_id: workspaceId, source: sourceName }),
      });
      const data = await res.json();
      if (data.success) {
        setStatus(data.status);
        if (!sourceName) {
          setMessages([]);
          setSummaryResult(null);
          setSelectedSource('');
        } else if (selectedSource === sourceName) {
          setSelectedSource('');
        }
      }
    } catch (err) {
      console.error('Failed to clear documents:', err);
    }
  };

  const handleAsk = async (e, overrideQuestion = null) => {
    if (e) e.preventDefault();
    const q = (overrideQuestion ?? question).trim();
    if (!q || isAsking) return;

    setQuestion('');
    setMessages((prev) => [...prev, { role: 'user', text: q }]);
    setIsAsking(true);

    try {
      const res = await fetch('/api/notes-rag/ask', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          workspace_id: workspaceId,
          question: q,
          source: selectedSource || null,
          history: messages.slice(-6).map((m) => ({ role: m.role, text: m.text })),
        }),
      });
      const data = await res.json();
      if (data.success) {
        setMessages((prev) => [
          ...prev,
          {
            role: 'assistant',
            text: data.answer,
            foundInContext: data.found_in_context,
            sources: data.sources || [],
            feedback: null,
          },
        ]);
      } else {
        setMessages((prev) => [
          ...prev,
          { role: 'assistant', text: data.error || 'Could not generate an answer.', foundInContext: false, sources: [] },
        ]);
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', text: 'Unable to reach the notes assistant service.', foundInContext: false, sources: [] },
      ]);
    } finally {
      setIsAsking(false);
    }
  };

  const handleFeedback = async (msgIdx, reward) => {
    const targetMsg = messages[msgIdx];
    if (!targetMsg || targetMsg.role !== 'assistant' || targetMsg.feedback === reward) return;

    setMessages((prev) =>
      prev.map((m, i) => (i === msgIdx ? { ...m, feedback: reward } : m))
    );

    const chunkIds = (targetMsg.sources || []).map((s) => s.chunk_id).filter(Boolean);
    try {
      const res = await fetch('/api/notes-rag/feedback', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          workspace_id: workspaceId,
          reward,
          chunk_ids: chunkIds,
          answer_length: (targetMsg.text || '').length,
        }),
      });
      const data = await res.json();
      if (data.success && data.rl_stats) {
        setRlStats(data.rl_stats);
      }
    } catch (err) {
      console.error('Feedback update failed:', err);
    }
  };

  const handleSummarize = async () => {
    if (isSummarizing) return;
    setIsSummarizing(true);
    setSummaryResult(null);

    try {
      const res = await fetch('/api/notes-rag/summarize', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          workspace_id: workspaceId,
          source: selectedSource || null,
          style: summaryStyle,
        }),
      });
      const data = await res.json();
      if (data.success && data.summary) {
        setSummaryResult(data);
      } else {
        setSummaryResult({
          success: false,
          summary: data.error || data.summary || 'Unable to generate summary. Please try again.',
        });
      }
    } catch (err) {
      setSummaryResult({
        success: false,
        summary: 'Unable to generate summary right now. Please try again.',
      });
    } finally {
      setIsSummarizing(false);
    }
  };

  const copySummary = () => {
    if (!summaryResult?.summary) return;
    navigator.clipboard.writeText(summaryResult.summary);
    setCopiedSummary(true);
    setTimeout(() => setCopiedSummary(false), 2000);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      <style>{`
        .notes-scroll-pane::-webkit-scrollbar {
          width: 8px;
          height: 8px;
        }
        .notes-scroll-pane::-webkit-scrollbar-track {
          background: #f1f5f9;
          border-radius: 999px;
        }
        .notes-scroll-pane::-webkit-scrollbar-thumb {
          background: #94a3b8;
          border-radius: 999px;
        }
        .notes-scroll-pane::-webkit-scrollbar-thumb:hover {
          background: #64748b;
        }
        .notes-math-inline .katex {
          font-size: 1.04em;
        }
        .notes-math-block {
          margin: 10px 0;
          padding: 10px 14px;
          background: #ffffff;
          border: 1px solid #e2e8f0;
          border-radius: 10px;
          overflow-x: auto;
          overflow-y: hidden;
          text-align: center;
        }
        .notes-math-block .katex-display {
          margin: 0;
        }
      `}</style>

      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
        <div style={{
          width: '44px',
          height: '44px',
          borderRadius: '14px',
          background: 'linear-gradient(135deg, #2563eb, #1d4ed8)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: '#fff',
          boxShadow: '0 6px 16px rgba(37, 99, 235, 0.25)',
        }}>
          <BookOpen className="size-6" />
        </div>
        <div>
          <h2 style={{ fontSize: '1.35rem', fontWeight: 800, margin: 0, color: '#0f172a' }}>
            Study Notes Assistant
          </h2>
          <p style={{ margin: '2px 0 0 0', fontSize: '0.84rem', color: '#64748b' }}>
            Upload your notes, slides, PDFs, or chapters to get detailed summaries and accurate answers strictly from your study materials
          </p>
        </div>
      </div>

      {/* Upload Box (Files + Folder) */}
      <div style={{
        border: '2px dashed rgba(37, 99, 235, 0.28)',
        borderRadius: '18px',
        padding: '22px',
        background: 'rgba(248, 250, 252, 0.9)',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        textAlign: 'center',
        gap: '12px',
      }}>
        <UploadCloud className="size-9" style={{ color: '#2563eb' }} />
        <div>
          <div style={{ fontWeight: 700, fontSize: '0.96rem', color: '#0f172a' }}>
            Upload Notes, Books, Slides, or a Study Folder
          </div>
          <div style={{ fontSize: '0.8rem', color: '#64748b', marginTop: '3px' }}>
            Supports PDF, PPTX/PPT, DOCX, TXT, and Markdown ({status.total_files} document(s) loaded)
          </div>
        </div>

        <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', justifyContent: 'center' }}>
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept=".pdf,.pptx,.ppt,.docx,.doc,.txt,.md,.csv"
            style={{ display: 'none' }}
            onChange={(e) => handleUploadFiles(e.target.files)}
          />
          <input
            ref={folderInputRef}
            type="file"
            webkitdirectory=""
            directory=""
            multiple
            style={{ display: 'none' }}
            onChange={(e) => handleUploadFiles(e.target.files)}
          />

          <button
            type="button"
            disabled={isUploading}
            onClick={() => fileInputRef.current?.click()}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '8px',
              padding: '10px 18px',
              borderRadius: '12px',
              border: 'none',
              background: '#1e293b',
              color: '#fff',
              fontWeight: 700,
              fontSize: '0.84rem',
              cursor: isUploading ? 'not-allowed' : 'pointer',
            }}
          >
            {isUploading ? <Loader2 className="size-4 animate-spin" /> : <FileText className="size-4" />}
            {isUploading ? 'Reading documents...' : 'Upload Files'}
          </button>

          <button
            type="button"
            disabled={isUploading}
            onClick={() => folderInputRef.current?.click()}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '8px',
              padding: '10px 18px',
              borderRadius: '12px',
              border: '1px solid #cbd5e1',
              background: '#fff',
              color: '#1e293b',
              fontWeight: 700,
              fontSize: '0.84rem',
              cursor: isUploading ? 'not-allowed' : 'pointer',
            }}
          >
            <FolderOpen className="size-4" style={{ color: '#2563eb' }} />
            Upload Folder
          </button>

          {status.total_files > 0 && (
            <button
              type="button"
              onClick={() => handleClear(null)}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                padding: '10px 14px',
                borderRadius: '12px',
                border: '1px solid #fecaca',
                background: '#fef2f2',
                color: '#b91c1c',
                fontWeight: 700,
                fontSize: '0.82rem',
                cursor: 'pointer',
              }}
            >
              <Trash2 className="size-4" />
              Clear All
            </button>
          )}
        </div>

        {uploadNotice && (
          <div style={{
            padding: '8px 14px',
            borderRadius: '10px',
            fontSize: '0.8rem',
            fontWeight: 600,
            background: uploadNotice.type === 'success' ? '#ecfdf5' : '#fef2f2',
            color: uploadNotice.type === 'success' ? '#047857' : '#b91c1c',
            border: `1px solid ${uploadNotice.type === 'success' ? '#a7f3d0' : '#fecaca'}`,
          }}>
            {uploadNotice.text}
          </div>
        )}
      </div>

      {/* Loaded Files & Scope Selector */}
      {status.files?.length > 0 && (
        <div style={{
          background: '#fff',
          border: '1px solid #e2e8f0',
          borderRadius: '14px',
          padding: '14px 16px',
          display: 'flex',
          flexDirection: 'column',
          gap: '10px',
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.82rem', fontWeight: 700, color: '#334155' }}>
                <BookOpen className="size-4" style={{ color: '#2563eb' }} />
                Loaded Study Materials ({status.total_files} file(s))
              </div>
              {rlStats.total_feedback > 0 && (
                <span style={{
                  fontSize: '0.72rem',
                  fontWeight: 700,
                  padding: '3px 9px',
                  borderRadius: '999px',
                  background: '#ecfdf5',
                  color: '#047857',
                  border: '1px solid #a7f3d0',
                }}>
                  Adapted from {rlStats.total_feedback} feedback response(s)
                </span>
              )}
            </div>
            <select
              value={selectedSource}
              onChange={(e) => setSelectedSource(e.target.value)}
              style={{
                padding: '5px 10px',
                borderRadius: '8px',
                border: '1px solid #cbd5e1',
                fontSize: '0.78rem',
                fontWeight: 600,
                color: '#1e293b',
              }}
            >
              <option value="">Search across: All uploaded documents</option>
              {status.files.map((f) => (
                <option key={f.name} value={f.name}>Only: {f.name}</option>
              ))}
            </select>
          </div>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
            {status.files.map((f) => (
              <span
                key={f.name}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '5px 10px',
                  borderRadius: '999px',
                  background: selectedSource === f.name ? '#dbeafe' : '#f1f5f9',
                  border: `1px solid ${selectedSource === f.name ? '#93c5fd' : '#e2e8f0'}`,
                  fontSize: '0.76rem',
                  fontWeight: 600,
                  color: '#1e293b',
                }}
              >
                <FileText className="size-3.5" style={{ color: '#2563eb' }} />
                {f.name}
                <button
                  type="button"
                  onClick={() => handleClear(f.name)}
                  title="Remove document"
                  style={{ border: 'none', background: 'transparent', cursor: 'pointer', padding: 0, display: 'flex', color: '#64748b' }}
                >
                  <X className="size-3.5" />
                </button>
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Mode Switcher */}
      <div style={{ display: 'flex', gap: '10px' }}>
        <button
          type="button"
          onClick={() => setMode('qa')}
          style={{
            flex: 1,
            padding: '12px 16px',
            borderRadius: '14px',
            border: mode === 'qa' ? '2px solid #2563eb' : '1px solid #e2e8f0',
            background: mode === 'qa' ? '#eff6ff' : '#fff',
            color: mode === 'qa' ? '#1d4ed8' : '#475569',
            fontWeight: 700,
            fontSize: '0.88rem',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '8px',
          }}
        >
          <Send className="size-4" />
          Ask Questions
        </button>
        <button
          type="button"
          onClick={() => setMode('summary')}
          style={{
            flex: 1,
            padding: '12px 16px',
            borderRadius: '14px',
            border: mode === 'summary' ? '2px solid #2563eb' : '1px solid #e2e8f0',
            background: mode === 'summary' ? '#eff6ff' : '#fff',
            color: mode === 'summary' ? '#1d4ed8' : '#475569',
            fontWeight: 700,
            fontSize: '0.88rem',
            cursor: 'pointer',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '8px',
          }}
        >
          <Sparkles className="size-4" />
          Summarize Notes
        </button>
      </div>

      {/* MODE 1: Q&A */}
      {mode === 'qa' && (
        <div style={{
          background: '#fff',
          border: '1px solid #e2e8f0',
          borderRadius: '18px',
          padding: '18px',
          display: 'flex',
          flexDirection: 'column',
          gap: '14px',
        }}>
          <div
            className="notes-scroll-pane"
            style={{
              minHeight: '240px',
              maxHeight: '440px',
              overflowY: 'auto',
              overflowX: 'auto',
              display: 'flex',
              flexDirection: 'column',
              gap: '12px',
              paddingRight: '8px',
            }}
          >
            {messages.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '40px 20px', color: '#64748b' }}>
                <div style={{ fontWeight: 700, color: '#1e293b', marginBottom: '6px' }}>
                  Ask any question from your uploaded files or folder
                </div>
                <div style={{ fontSize: '0.82rem', maxWidth: '540px', margin: '0 auto 14px' }}>
                  Ask specific topic questions or general ones like &ldquo;Give me about this document in 5 lines&rdquo; or &ldquo;Explain this topic&rdquo;.
                  If a topic is outside your uploaded notes, you will be notified immediately.
                </div>
                {status.total_chunks > 0 && (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px', justifyContent: 'center' }}>
                    {[
                      'Give me about this document in 5 lines',
                      'What is the main objective of this document?',
                      'Explain the important topics in simple words',
                      'Who won the 2022 FIFA World Cup?',
                    ].map((sample) => (
                      <button
                        key={sample}
                        type="button"
                        onClick={() => handleAsk(null, sample)}
                        style={{
                          padding: '6px 12px',
                          borderRadius: '999px',
                          border: '1px solid #cbd5e1',
                          background: '#f8fafc',
                          fontSize: '0.76rem',
                          fontWeight: 600,
                          color: '#334155',
                          cursor: 'pointer',
                        }}
                      >
                        {sample}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ) : (
              messages.map((msg, idx) => (
                <div
                  key={idx}
                  style={{
                    alignSelf: msg.role === 'user' ? 'flex-end' : 'flex-start',
                    maxWidth: '88%',
                    padding: '12px 16px',
                    borderRadius: '14px',
                    background:
                      msg.role === 'user'
                        ? '#1e293b'
                        : msg.foundInContext === false
                        ? '#fffbeb'
                        : '#f8fafc',
                    color: msg.role === 'user' ? '#fff' : '#0f172a',
                    border:
                      msg.role === 'user'
                        ? 'none'
                        : msg.foundInContext === false
                        ? '1px solid #fcd34d'
                        : '1px solid #e2e8f0',
                  }}
                >
                  {msg.role === 'assistant' && (
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '6px', fontSize: '0.74rem', fontWeight: 700 }}>
                      {msg.foundInContext === false ? (
                        <>
                          <AlertTriangle className="size-3.5" style={{ color: '#d97706' }} />
                          <span style={{ color: '#b45309' }}>Not Found in Uploaded Notes</span>
                        </>
                      ) : (
                        <>
                          <CheckCircle2 className="size-3.5" style={{ color: '#059669' }} />
                          <span style={{ color: '#047857' }}>Answered from Your Notes</span>
                        </>
                      )}
                    </div>
                  )}

                  {msg.role === 'user' ? (
                    <div style={{ fontSize: '0.89rem', lineHeight: 1.55 }}>{msg.text}</div>
                  ) : (
                    <FormattedStudyText content={msg.text} />
                  )}

                  {msg.role === 'assistant' && msg.foundInContext !== false && (
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '10px', paddingTop: '8px', borderTop: '1px dashed #e2e8f0' }}>
                      <span style={{ fontSize: '0.72rem', color: '#64748b', fontWeight: 600 }}>Was this answer helpful?</span>
                      <button
                        type="button"
                        onClick={() => handleFeedback(idx, 1)}
                        style={{
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: '4px',
                          padding: '3px 9px',
                          borderRadius: '999px',
                          border: msg.feedback === 1 ? '1px solid #059669' : '1px solid #cbd5e1',
                          background: msg.feedback === 1 ? '#ecfdf5' : '#fff',
                          color: msg.feedback === 1 ? '#047857' : '#475569',
                          fontSize: '0.72rem',
                          fontWeight: 700,
                          cursor: 'pointer',
                        }}
                      >
                        <ThumbsUp className="size-3" />
                        Helpful
                      </button>
                      <button
                        type="button"
                        onClick={() => handleFeedback(idx, -1)}
                        style={{
                          display: 'inline-flex',
                          alignItems: 'center',
                          gap: '4px',
                          padding: '3px 9px',
                          borderRadius: '999px',
                          border: msg.feedback === -1 ? '1px solid #dc2626' : '1px solid #cbd5e1',
                          background: msg.feedback === -1 ? '#fef2f2' : '#fff',
                          color: msg.feedback === -1 ? '#b91c1c' : '#475569',
                          fontSize: '0.72rem',
                          fontWeight: 700,
                          cursor: 'pointer',
                        }}
                      >
                        <ThumbsDown className="size-3" />
                        Improve
                      </button>
                    </div>
                  )}

                  {msg.sources?.length > 0 && (
                    <div style={{ marginTop: '10px', paddingTop: '8px', borderTop: '1px solid #e2e8f0' }}>
                      <div style={{ fontSize: '0.72rem', fontWeight: 700, color: '#64748b', marginBottom: '4px' }}>
                        References in your notes:
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                        {msg.sources.map((src, sIdx) => (
                          <div key={sIdx} style={{ fontSize: '0.74rem', color: '#475569', background: '#fff', padding: '6px 8px', borderRadius: '8px', border: '1px solid #e2e8f0' }}>
                            <strong>{src.source}</strong> ({src.location})
                            <div style={{ color: '#64748b', marginTop: '2px' }}>{src.snippet}</div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ))
            )}
            {isAsking && (
              <div style={{ alignSelf: 'flex-start', padding: '10px 14px', borderRadius: '12px', background: '#f8fafc', border: '1px solid #e2e8f0', fontSize: '0.84rem', color: '#475569', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Loader2 className="size-4 animate-spin" />
                Finding answer in your notes...
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          <form onSubmit={handleAsk} style={{ display: 'flex', gap: '10px' }}>
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder={
                status.total_chunks > 0
                  ? 'Ask a question (e.g. "Explain this topic", "Give me about this pdf in 5 lines", or any specific question)...'
                  : 'Upload notes or a folder above first...'
              }
              style={{
                flex: 1,
                padding: '12px 16px',
                borderRadius: '12px',
                border: '1px solid #cbd5e1',
                fontSize: '0.88rem',
                outline: 'none',
              }}
            />
            <button
              type="submit"
              disabled={isAsking || !question.trim()}
              style={{
                padding: '12px 20px',
                borderRadius: '12px',
                border: 'none',
                background: '#2563eb',
                color: '#fff',
                fontWeight: 700,
                fontSize: '0.86rem',
                cursor: isAsking || !question.trim() ? 'not-allowed' : 'pointer',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                opacity: isAsking || !question.trim() ? 0.6 : 1,
              }}
            >
              <Send className="size-4" />
              Ask
            </button>
          </form>
        </div>
      )}

      {/* MODE 2: SUMMARIZATION */}
      {mode === 'summary' && (
        <div style={{
          background: '#fff',
          border: '1px solid #e2e8f0',
          borderRadius: '18px',
          padding: '20px',
          display: 'flex',
          flexDirection: 'column',
          gap: '14px',
        }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <label style={{ fontSize: '0.82rem', fontWeight: 700, color: '#334155' }}>Summary Style:</label>
              <select
                value={summaryStyle}
                onChange={(e) => setSummaryStyle(e.target.value)}
                style={{
                  padding: '8px 12px',
                  borderRadius: '10px',
                  border: '1px solid #cbd5e1',
                  fontSize: '0.82rem',
                  fontWeight: 600,
                }}
              >
                <option value="structured">Detailed Study Guide (Overview + All Major Topics + Takeaways)</option>
                <option value="bullets">Quick Bullet-Point Revision Notes</option>
              </select>
            </div>

            <button
              type="button"
              disabled={isSummarizing || status.total_chunks === 0}
              onClick={handleSummarize}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '8px',
                padding: '10px 20px',
                borderRadius: '12px',
                border: 'none',
                background: '#2563eb',
                color: '#fff',
                fontWeight: 700,
                fontSize: '0.86rem',
                cursor: isSummarizing || status.total_chunks === 0 ? 'not-allowed' : 'pointer',
                opacity: isSummarizing || status.total_chunks === 0 ? 0.6 : 1,
              }}
            >
              {isSummarizing ? <Loader2 className="size-4 animate-spin" /> : <Sparkles className="size-4" />}
              {isSummarizing ? 'Generating detailed summary...' : 'Generate Detailed Summary'}
            </button>
          </div>

          {summaryResult && (
            <div style={{
              background: summaryResult.success ? '#f8fafc' : '#fef2f2',
              border: `1px solid ${summaryResult.success ? '#e2e8f0' : '#fecaca'}`,
              borderRadius: '14px',
              padding: '16px 18px',
            }}>
              <div style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                marginBottom: '12px',
                paddingBottom: '10px',
                borderBottom: '1px solid #e2e8f0',
              }}>
                <span style={{ fontSize: '0.82rem', fontWeight: 700, color: summaryResult.success ? '#1d4ed8' : '#b91c1c' }}>
                  {summaryResult.success
                    ? `Study Summary (${summaryResult.sources_used?.join(', ') || 'Uploaded Notes'})`
                    : 'Summary Error'}
                </span>
                {summaryResult.success && (
                  <button
                    type="button"
                    onClick={copySummary}
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '5px',
                      padding: '5px 10px',
                      borderRadius: '8px',
                      border: '1px solid #cbd5e1',
                      background: '#fff',
                      fontSize: '0.76rem',
                      fontWeight: 600,
                      cursor: 'pointer',
                    }}
                  >
                    {copiedSummary ? <Check className="size-3.5" style={{ color: '#059669' }} /> : <Copy className="size-3.5" />}
                    {copiedSummary ? 'Copied' : 'Copy'}
                  </button>
                )}
              </div>

              {/* Scrollable Rich-Formatted Summary Body */}
              <div
                className="notes-scroll-pane"
                style={{
                  maxHeight: '460px',
                  overflowY: 'auto',
                  overflowX: 'auto',
                  paddingRight: '10px',
                }}
              >
                <FormattedStudyText content={summaryResult.summary} />
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
