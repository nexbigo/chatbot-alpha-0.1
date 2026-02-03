import React, { useState, useEffect, useRef } from 'react';
import './App.css';
import ChatInterface from './components/ChatInterface';
import Sidebar from './components/Sidebar';
import ModelSelector from './components/ModelSelector';
import AuthModal from './components/AuthModal';
import { getSessions, signIn, registerUser, getMe } from './services/api';
import { getAccessToken, setAccessToken, setUser, getUser, clearAuth } from './utils/auth';

function App() {
  const [sessions, setSessions] = useState([]);
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [selectedModel, setSelectedModel] = useState('qwen3-software');
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [user, setUserState] = useState(getUser());
  const [authModal, setAuthModal] = useState(null);

  useEffect(() => {
    loadSessions();
  }, []);

  useEffect(() => {
    if (getAccessToken()) {
      getMe()
        .then((data) => {
          setUserState(data);
          setUser(data);
        })
        .catch(() => clearAuth());
    }
  }, []);

  const loadSessions = async (selectFirst = false) => {
    try {
      const data = await getSessions();
      setSessions(data);
      if (data.length > 0 && (selectFirst || !currentSessionId)) {
        setCurrentSessionId(data[0].id);
      } else if (data.length === 0) {
        setCurrentSessionId(null);
      }
    } catch (error) {
      console.error('Error loading sessions:', error);
    }
  };

  const handleAuthSuccess = async (mode, payload) => {
    const res = mode === 'signin'
      ? await signIn(payload.email, payload.password)
      : await registerUser({ email: payload.email, password: payload.password, name: payload.name });
    setAccessToken(res.access_token);
    setUser(res.user);
    setUserState(res.user);
    setCurrentSessionId(null);
    await loadSessions(true);
  };

  const handleSignOut = () => {
    clearAuth();
    setUserState(null);
    setCurrentSessionId(null);
    loadSessions(true);
  };

  const handleNewChat = async () => {
    setCurrentSessionId(null);
    setSidebarOpen(true);
  };

  const handleSessionSelect = (sessionId) => {
    setCurrentSessionId(sessionId);
  };

  const handleSessionCreated = (newSession) => {
    setSessions([newSession, ...sessions]);
    setCurrentSessionId(newSession.id);
  };

  return (
    <div className="app">
      <Sidebar
        sessions={sessions}
        currentSessionId={currentSessionId}
        onSessionSelect={handleSessionSelect}
        onNewChat={handleNewChat}
        onSessionsUpdate={loadSessions}
        isOpen={sidebarOpen}
        onToggle={() => setSidebarOpen(!sidebarOpen)}
      />
      <div className="main-content">
        <div className="header">
          <button
            className="sidebar-toggle"
            onClick={() => setSidebarOpen(!sidebarOpen)}
          >
            ☰
          </button>
          <ModelSelector
            selectedModel={selectedModel}
            onModelChange={setSelectedModel}
          />
          <div className="header-auth">
            {user && !user.is_guest ? (
              <>
                <span className="header-user-email" title={user.email}>{user.email}</span>
                <button type="button" className="header-signout" onClick={handleSignOut}>
                  Sign out
                </button>
              </>
            ) : (
              <>
                <button type="button" className="header-signin" onClick={() => setAuthModal('signin')}>
                  Sign in
                </button>
                <button type="button" className="header-register" onClick={() => setAuthModal('register')}>
                  Register
                </button>
              </>
            )}
          </div>
        </div>
        {authModal && (
          <AuthModal
            mode={authModal}
            onClose={() => setAuthModal(null)}
            onSuccess={handleAuthSuccess}
          />
        )}
        <ChatInterface
          sessionId={currentSessionId}
          selectedModel={selectedModel}
          onSessionCreated={handleSessionCreated}
        />
      </div>
    </div>
  );
}

export default App;
