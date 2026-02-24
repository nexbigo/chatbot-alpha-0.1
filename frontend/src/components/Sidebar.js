import React, { useState, useEffect, useRef } from 'react';
import './Sidebar.css';
import { FiMessageSquare, FiPlus, FiX, FiTrash2 } from 'react-icons/fi';
import { format } from 'date-fns';
import { getSessions, deleteSession } from '../services/api';

function Sidebar({ sessions, currentSessionId, onSessionSelect, onNewChat, onSessionsUpdate, isOpen, onToggle }) {
  const [localSessions, setLocalSessions] = useState(sessions);
  const [width, setWidth] = useState(280);
  const isResizingRef = useRef(false);

  useEffect(() => {
    setLocalSessions(sessions);
  }, [sessions]);

  useEffect(() => {
    // Load saved width
    try {
      const raw = localStorage.getItem('chatbot_sidebar_width');
      const parsed = raw ? parseInt(raw, 10) : NaN;
      if (!Number.isNaN(parsed) && parsed >= 200 && parsed <= 480) {
        setWidth(parsed);
      }
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    const handleMouseMove = (e) => {
      if (!isResizingRef.current) return;
      const newWidth = Math.min(480, Math.max(200, e.clientX));
      setWidth(newWidth);
    };
    const handleMouseUp = () => {
      if (!isResizingRef.current) return;
      isResizingRef.current = false;
      try {
        localStorage.setItem('chatbot_sidebar_width', String(width));
      } catch {
        // ignore
      }
    };
    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseup', handleMouseUp);
    return () => {
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
    };
  }, [width]);

  const startResize = (e) => {
    e.preventDefault();
    isResizingRef.current = true;
  };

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
      <div
        className={`sidebar ${isOpen ? 'open' : 'closed'}`}
        style={isOpen ? { width: `${width}px` } : {}}
      >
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
        {isOpen && <div className="sidebar-resizer" onMouseDown={startResize} />}
      </div>
    </>
  );
}

export default Sidebar;
