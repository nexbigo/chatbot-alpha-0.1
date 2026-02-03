import React from 'react';
import './MessageList.css';
import Message from './Message';

function MessageList({ messages, onRegenerated }) {
  return (
    <div className="message-list">
      {messages.map((message) => (
        <Message key={message.id} message={message} onRegenerated={onRegenerated} />
      ))}
    </div>
  );
}

export default MessageList;
