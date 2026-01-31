import React, { useState } from 'react';
import './Message.css';
import { format } from 'date-fns';
import { BlockMath } from "react-katex";
import { FiThumbsUp, FiThumbsDown, FiCopy, FiVolume2, FiRefreshCw, FiFlag, FiGitBranch } from 'react-icons/fi';
import "katex/dist/katex.min.css";

function Message({ message }) {
  const [isHovered, setIsHovered] = useState(false);
  const isUser = message.role === 'user';

  const handleReaction = async (reactionType) => {
    try {
      const response = await fetch(`/api/reactions/messages/${message.id}/reactions`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ reaction_type: reactionType }),
      });

      if (!response.ok) {
        throw new Error('Failed to add reaction');
      }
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
      const response = await fetch(`/api/reactions/messages/${message.id}/regenerate`, {
        method: 'POST',
      });

      if (!response.ok) {
        throw new Error('Failed to regenerate');
      }

      const data = await response.json();
      window.location.reload();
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
        const parsedContent = JSON.parse(message.content);
        return (
          <>
            {parsedContent && (
              <>
                <Section title="Problem">
                  {/* <BlockMath math={parsedContent.problem} /> */}
                  <p className='math-problem'>
                    {parsedContent.problem}
                  </p>
                </Section>

                {parsedContent.formulas?.length > 0 && (
                  <Section title="Formulas" centered>
                    {parsedContent.formulas.map((f, i) => (
                      <BlockMath key={i} math={f} />
                    ))}
                  </Section>
                )}

                {parsedContent.steps?.length > 0 && (
                  <Section title="Solution Steps">
                    {parsedContent.steps.map((s, i) => (
                      <div key={i} className="step">
                        <span className="step-label">Step {i + 1}</span>
                        <BlockMath math={s} />
                      </div>
                    ))}
                  </Section>
                )}

                {parsedContent.final?.length > 0 && (
                  <Section title="Final Answer" highlight>
                    {parsedContent.final.map((f, i) => (
                      <BlockMath key={i} math={f} />
                    ))}
                  </Section>
                )}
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
    </div>
  );
}

export default Message;
