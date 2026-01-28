import React, { useState, useEffect, useRef } from 'react';
import './ChatInterface.css';
import MessageList from './MessageList';
import MessageInput from './MessageInput';
import { sendMessage, getSession } from '../services/api';

function ChatInterface({ sessionId, selectedModel, onSessionCreated }) {
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (sessionId) {
      loadSessionMessages();
    } else {
      setMessages([]);
    }
  }, [sessionId]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadSessionMessages = async () => {
    try {
      const session = await getSession(sessionId);
      setMessages(session.messages || []);
    } catch (error) {
      console.error('Error loading session:', error);
      setError('Failed to load conversation');
    }
  };

  const handleSendMessage = async (text) => {
    if (!text.trim() || loading) return;

    const userMessage = {
      id: Date.now(),
      role: 'user',
      content: text,
      created_at: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setLoading(true);
    setError(null);

    try {
      const response = await sendMessage({
        message: text,
        session_id: sessionId,
        model_id: selectedModel
      });

      const assistantMessage = {
        id: response.message_id,
        role: 'assistant',
        content: response.response,
        model: response.model,
        created_at: new Date().toISOString()
      };

      setMessages(prev => [...prev, assistantMessage]);

      // If this was a new session, notify parent
      if (!sessionId && response.session_id) {
        onSessionCreated({
          id: response.session_id,
          title: text.substring(0, 50),
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
          message_count: 2
        });
      }
    } catch (error) {
      console.error('Error sending message:', error);
      setError('Failed to send message. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="chat-interface">
      <div className="messages-container">
        {messages.length === 0 && (
          <div className="empty-state">
            <h2>Start a conversation</h2>
            <p>Send a message to begin chatting with the AI</p>
          </div>
        )}
        <MessageList messages={messages} />
        {loading && (
          <div className="loading-indicator">
            <div className="typing-dots">
              <span></span>
              <span></span>
              <span></span>
            </div>
          </div>
        )}
        {error && (
          <div className="error-message">
            {error}
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>
      <MessageInput onSend={handleSendMessage} disabled={loading} />
    </div>
  );
}

export default ChatInterface;
