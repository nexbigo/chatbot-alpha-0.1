import React, { useState } from 'react';
import './Message.css';
import ReactionMenu from './ReactionMenu';
import { format } from 'date-fns';
import { BlockMath } from "react-katex";
import "katex/dist/katex.min.css";

function Message({ message }) {
  const [showReactions, setShowReactions] = useState(false);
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

      setShowReactions(false);
    } catch (error) {
      console.error('Error adding reaction:', error);
    }
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
    setShowReactions(false);
  };

  const handleReadAloud = () => {
    if ('speechSynthesis' in window) {
      const utterance = new SpeechSynthesisUtterance(message.content);
      window.speechSynthesis.speak(utterance);
    }
    setShowReactions(false);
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
      // Reload the page or update messages
      window.location.reload();
    } catch (error) {
      console.error('Error regenerating:', error);
    }
    setShowReactions(false);
  };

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
    else {
      return message.content;
    }
  }

  return (
    <div className={`message ${isUser ? 'user-message' : 'assistant-message'}`}>
      <div className="message-content">
        <div className="message-text">
          {
            <FormatMessage />
          }
        </div>
        {!isUser && message.model && (
          <div className="message-model">Model: {message.model}</div>
        )}
        <div className="message-time">
          {format(new Date(message.created_at), 'HH:mm')}
        </div>
      </div>
      {!isUser && (
        <div className="message-actions">
          <button
            className="reaction-button"
            onClick={() => setShowReactions(!showReactions)}
            title="Reactions"
          >
            ⋮
          </button>
          {showReactions && (
            <ReactionMenu
              onReaction={handleReaction}
              onCopy={handleCopy}
              onReadAloud={handleReadAloud}
              onRegenerate={handleRegenerate}
              onClose={() => setShowReactions(false)}
            />
          )}
        </div>
      )}
    </div>
  );
}

export default Message;
