import React, { useState, useEffect } from 'react';
import './Sidebar.css';
import { FiMessageSquare, FiPlus, FiX, FiTrash2 } from 'react-icons/fi';
import { format } from 'date-fns';
import { getSessions, deleteSession } from '../services/api';

function Sidebar({ sessions, currentSessionId, onSessionSelect, onNewChat, onSessionsUpdate, isOpen, onToggle }) {
  const [localSessions, setLocalSessions] = useState(sessions);

  useEffect(() => {
    setLocalSessions(sessions);
  }, [sessions]);

  const handleDeleteSession = async (sessionId, e) => {
    e.stopPropagation();
    if (window.confirm('Are you sure you want to delete this conversation?')) {
      try {
        await deleteSession(sessionId);
        onSessionsUpdate();
      } catch (error) {
        console.error('Error deleting session:', error);
      }
    }
  };

  return (
    <>
      {isOpen && <div className="sidebar-overlay" onClick={onToggle} />}
      <div className={`sidebar ${isOpen ? 'open' : 'closed'}`}>
        <div className="sidebar-header">
          <button className="new-chat-button" onClick={onNewChat}>
            <FiPlus /> New Chat
          </button>
          {/* <button className="close-sidebar-button" onClick={onToggle}>
            <FiX />
          </button> */}
        </div>
        <div className="sidebar-content">
          <div className="sessions-list">
            {localSessions.length === 0 ? (
              <div className="empty-sessions">
                <p>No conversations yet</p>
                <p className="empty-hint">Start a new chat to begin</p>
              </div>
            ) : (
              localSessions.map((session) => (
                <div
                  key={session.id}
                  className={`session-item ${session.id === currentSessionId ? 'active' : ''}`}
                  onClick={() => onSessionSelect(session.id)}
                >
                  <FiMessageSquare className="session-icon" />
                  <div className="session-info">
                    <div className="session-title">{session.title}</div>
                    <div className="session-meta">
                      {session.message_count} messages • {format(new Date(session.updated_at), 'MMM d')}
                    </div>
                  </div>
                  <button
                    className="delete-session-button"
                    onClick={(e) => handleDeleteSession(session.id, e)}
                    title="Delete conversation"
                  >
                    <FiTrash2 />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </>
  );
}

export default Sidebar;
