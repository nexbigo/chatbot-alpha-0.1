import React, { useState, useEffect, useRef } from 'react';
import './Message.css';
import { format } from 'date-fns';
import { BlockMath } from "react-katex";
import { FiThumbsUp, FiThumbsDown, FiCopy, FiVolume2, FiRefreshCw, FiFlag, FiGitBranch, FiPaperclip } from 'react-icons/fi';
import { getAttachmentBlobUrl, addReaction, regenerateMessage } from '../services/api';
import "katex/dist/katex.min.css";

function Message({ message, onRegenerated }) {
  const [isHovered, setIsHovered] = useState(false);
  const [previewAttachment, setPreviewAttachment] = useState(null);
  const [previewBlobUrl, setPreviewBlobUrl] = useState(null);
  const previewBlobUrlRef = useRef(null);
  const isUser = message.role === 'user';

  useEffect(() => {
    if (!previewAttachment || previewAttachment.file_type !== 'image' || !previewAttachment.id) {
      setPreviewBlobUrl(null);
      return;
    }
    let cancelled = false;
    getAttachmentBlobUrl(previewAttachment.id)
      .then((url) => {
        if (cancelled && url) {
          URL.revokeObjectURL(url);
          return;
        }
        if (previewBlobUrlRef.current) URL.revokeObjectURL(previewBlobUrlRef.current);
        previewBlobUrlRef.current = url;
        setPreviewBlobUrl(url);
      })
      .catch(() => { });
    return () => {
      cancelled = true;
      if (previewBlobUrlRef.current) {
        URL.revokeObjectURL(previewBlobUrlRef.current);
        previewBlobUrlRef.current = null;
      }
    };
  }, [previewAttachment?.id, previewAttachment?.file_type]);

  const handleReaction = async (reactionType) => {
    try {
      await addReaction(message.id, reactionType);
    } catch (error) {
      console.error('Error adding reaction:', error);
    }
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
  };

  const handleReadAloud = () => {
    if ('speechSynthesis' in window) {
      const utterance = new SpeechSynthesisUtterance(message.content);
      window.speechSynthesis.speak(utterance);
    }
  };

  const handleRegenerate = async () => {
    try {
      await regenerateMessage(message.id);
      if (onRegenerated) onRegenerated();
      else window.location.reload();
    } catch (error) {
      console.error('Error regenerating:', error);
    }
  };

  const reactionButtons = [
    { type: 'good', label: 'Good answer', icon: FiThumbsUp },
    { type: 'bad', label: 'Bad answer', icon: FiThumbsDown },
    { type: 'copy', label: 'Copy', icon: FiCopy, isAction: true },
    { type: 'read_aloud', label: 'Read aloud', icon: FiVolume2, isAction: true },
    { type: 'regenerate', label: 'Regenerate', icon: FiRefreshCw, isAction: true },
    { type: 'report', label: 'Report', icon: FiFlag },
    { type: 'branch', label: 'Branch', icon: FiGitBranch },
  ];

  function Section({ title, children, highlight, centered }) {
    return (
      <div className={`section ${highlight ? "highlight" : ""} ${centered ? "math-center" : ""}`}>
        <h2>{title}</h2>
        {children}
      </div>
    );
  }

  const FormatMessage = () => {
    if (message.model == "qwen3-math" && !isUser) {
      try {

        if (message.content.includes('\"')) {
          message.content.split('\"').join('"')
        }
        const parsedContent = JSON.parse(message.content);

        return (
          <>
            {parsedContent && (
              <>
                <Section title="Problem">
                  <BlockMath math={parsedContent.problem} />
                  {/* <p className='math-problem'> */}
                  {/* {parsedContent.problem} */}
                  {/* </p> */}
                </Section>
                {/* 
                {parsedContent.formulas?.length > 0 && (
                  <Section title="Formulas" centered>
                    {parsedContent.formulas.map((f, i) => (
                      <BlockMath key={i} math={f} />
                    ))}
                  </Section>
                )} */}

                {parsedContent.steps?.length > 0 && (
                  <Section title="Solution Steps">
                    {parsedContent.steps.map((s, i) => (
                      <div key={i} className="step">
                        {/* <span className="step-label">Step {i + 1}</span> */}
                        <BlockMath math={s} />
                      </div>
                    ))}
                  </Section>
                )}

                {/* {parsedContent.final?.length > 0 && (
                  <Section title="Final Answer" highlight>
                    {parsedContent.final.map((f, i) => (
                      <BlockMath key={i} math={f} />
                    ))}
                  </Section>
                )} */}

                {
                  parsedContent.final&&<Section title="Final Answer" highlight>
                    <BlockMath math={parsedContent.final} />
                    {/* <p className='math-problem'> */}
                    {/* {parsedContent.problem} */}
                    {/* </p> */}
                  </Section>
                }
              </>
            )}
          </>
        )
      } catch (error) {
        console.log(error);
        return message.content
      }
    }
    else if (message.model == "qwen3-rag") {
      try {
        const parsedContent = JSON.parse(message.content);
        return (
          <>
            {parsedContent && (
              <>
                <Section title="RAG Context">
                  {parsedContent.map((c, i) => (
                    <div key={i} className="rag-chunk">
                      <div className="rag-chunk-content">{c.content}</div>
                      <div className="rag-chunk-meta">
                        {c.score != null && (
                          <span className="rag-meta-item rag-score">
                            Score: {(typeof c.score === 'number' ? c.score : parseFloat(c.score) || 0).toFixed(3)}
                          </span>
                        )}
                        {c.filename && (
                          <span className="rag-meta-item rag-filename" title={c.filename}>
                            {c.filename}
                          </span>
                        )}
                        {(c.chunk_index != null || c.chunk_id != null) && (
                          <span className="rag-meta-item rag-chunk-id">
                            Chunk #{c.chunk_index ?? c.chunk_id ?? i + 1}
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </Section>
              </>
            )}
          </>
        )
      } catch (error) {
        console.log(error);
        return message.content
      }
    }
    else {
      return message.content;
    }
  }

  return (
    <div
      className={`message ${isUser ? 'user-message' : 'assistant-message'}`}
      onMouseEnter={() => !isUser && setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      <div className="message-content">
        <div className="message-text">
          {
            <FormatMessage />
          }
        </div>
        {message.has_attachments && message.attachment_count > 0 && (message.attachments || []).length > 0 && (
          <div className="message-attachments">
            <span className="message-attachments-label">
              <FiPaperclip /> Attachments:
            </span>
            <div className="message-attachments-list">
              {(message.attachments || []).map((a) => (
                <button
                  key={a.id ?? `temp-${a.filename}`}
                  type="button"
                  className="message-attachment-link"
                  onClick={() => {
                    if (!a.id) return;
                    if (a.file_type === 'image') {
                      setPreviewAttachment(a);
                    } else {
                      getAttachmentBlobUrl(a.id).then((url) => window.open(url, '_blank'));
                    }
                  }}
                  title={a.id ? (a.file_type === 'image' ? 'Click to preview' : 'Click to open') : 'Loading...'}
                  disabled={!a.id}
                >
                  {a.filename}
                </button>
              ))}
            </div>
          </div>
        )}
        {!isUser && message.model && (
          <div className="message-model">Model: {message.model}</div>
        )}
        <div className="message-footer">
          <span className="message-time">
            {format(new Date(message.created_at), 'HH:mm')}
          </span>
          {!isUser && isHovered && (
            <div className="reaction-icons">
              {reactionButtons.map(({ type, label, icon: Icon, isAction }) => (
                <button
                  key={type}
                  className="reaction-icon-btn"
                  title={label}
                  onClick={() => {
                    if (isAction) {
                      if (type === 'copy') handleCopy();
                      else if (type === 'read_aloud') handleReadAloud();
                      else if (type === 'regenerate') handleRegenerate();
                    } else {
                      handleReaction(type);
                    }
                  }}
                >
                  <Icon />
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
      {previewAttachment && previewAttachment.file_type === 'image' && (
        <div
          className="attachment-preview-overlay"
          onClick={() => setPreviewAttachment(null)}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => e.key === 'Escape' && setPreviewAttachment(null)}
          aria-label="Close preview"
        >
          <div
            className="attachment-preview-content"
            onClick={(e) => e.stopPropagation()}
          >
            <img
              src={previewBlobUrl || ''}
              alt={previewAttachment.filename}
              className="attachment-preview-img"
            />
            <button
              type="button"
              className="attachment-preview-close"
              onClick={() => setPreviewAttachment(null)}
            >
              ×
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default Message;
