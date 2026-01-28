import React from 'react';
import './ReactionMenu.css';
import { FiThumbsUp, FiThumbsDown, FiCopy, FiVolume2, FiRefreshCw, FiFlag, FiGitBranch } from 'react-icons/fi';

function ReactionMenu({ onReaction, onCopy, onReadAloud, onRegenerate, onClose }) {
  const reactions = [
    { type: 'good', label: 'Good answer', icon: FiThumbsUp, action: onReaction },
    { type: 'bad', label: 'Bad answer', icon: FiThumbsDown, action: onReaction },
    { type: 'copy', label: 'Copy', icon: FiCopy, action: onCopy },
    { type: 'read_aloud', label: 'Read aloud', icon: FiVolume2, action: onReadAloud },
    { type: 'regenerate', label: 'Regenerate answer', icon: FiRefreshCw, action: onRegenerate },
    { type: 'report', label: 'Report message', icon: FiFlag, action: onReaction },
    { type: 'branch', label: 'Branch in new chat', icon: FiGitBranch, action: onReaction },
  ];

  return (
    <div className="reaction-menu" onClick={(e) => e.stopPropagation()}>
      {reactions.map((reaction) => {
        const Icon = reaction.icon;
        return (
          <button
            key={reaction.type}
            className="reaction-item"
            onClick={() => {
              if (reaction.type === 'copy' || reaction.type === 'read_aloud' || reaction.type === 'regenerate') {
                reaction.action();
              } else {
                reaction.action(reaction.type);
              }
            }}
          >
            <Icon className="reaction-icon" />
            <span>{reaction.label}</span>
          </button>
        );
      })}
    </div>
  );
}

export default ReactionMenu;
