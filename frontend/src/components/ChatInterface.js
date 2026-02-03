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

  const handleSendMessage = async (text, files = null) => {
    const hasText = text && text.trim();
    const hasFiles = files && files.length > 0;
    if ((!hasText && !hasFiles) || loading) return;

    const displayText = hasText ? text : `[${files.length} attachment(s)]`;
    const userMessage = {
      id: Date.now(),
      role: 'user',
      content: displayText,
      created_at: new Date().toISOString(),
      has_attachments: !!hasFiles,
      attachment_count: files?.length || 0,
      attachments: (files || []).map((f, i) => ({
        id: null,
        filename: f.name,
        file_type: f.type?.startsWith('image/') ? 'image' : f.type?.startsWith('audio/') ? 'audio' : f.type?.startsWith('video/') ? 'video' : 'document',
      })),
    };

    setMessages(prev => [...prev, userMessage]);
    setLoading(true);
    setError(null);

    try {
      const response = await sendMessage(
        {
          message: text || '',
          session_id: sessionId,
          model_id: selectedModel
        },
        files && files.length ? files : null
      );

      const assistantMessage = {
        id: response.message_id,
        role: 'assistant',
        content: response.response,
        model: response.model,
        created_at: new Date().toISOString()
      };

      setMessages(prev => [...prev, assistantMessage]);

      // Refetch session to get full message data including attachments (for preview)
      const sid = response.session_id || sessionId;
      if (sid) {
        try {
          const session = await getSession(sid);
          setMessages(session.messages || []);
        } catch {
          // Keep local messages if refetch fails
        }
      }

      if (!sessionId && response.session_id) {
        onSessionCreated({
          id: response.session_id,
          title: displayText.substring(0, 50),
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
        <MessageList messages={messages} onRegenerated={sessionId ? loadSessionMessages : undefined} />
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
