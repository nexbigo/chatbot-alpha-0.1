import React, { useState, useEffect } from 'react';
import { Switch, Route, Redirect, Link } from 'react-router-dom';
import './App.css';
import ChatInterface from './components/ChatInterface';
import Sidebar from './components/Sidebar';
import ModelSelector from './components/ModelSelector';
import AuthModal from './components/AuthModal';
import { getSessions, signIn, registerUser, getMe } from './services/api';
import { getAccessToken, setAccessToken, setUser, getUser, clearAuth } from './utils/auth';
import AdminLogin from './pages/AdminLogin';
import AdminDashboard from './pages/AdminDashboard';
import AdminUsers from './pages/AdminUsers';
import AdminUserDetail from './pages/AdminUserDetail';
import AdminReports from './pages/AdminReports';
import SubscriptionPage from './pages/SubscriptionPage';
import AdminRoute from './components/admin/AdminRoute';

function ChatApp() {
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
                {(user.subscription_plan || '').toLowerCase() === '' ||
                (user.subscription_plan || '').toLowerCase() === 'free' ? (
                  <Link to="/subscribe" className="header-upgrade">
                    Upgrade
                  </Link>
                ) : null}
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

function App() {
  return (
    <Switch>
      <Route exact path="/" component={ChatApp} />
      <Route path="/subscribe" component={SubscriptionPage} />
      <Route path="/admin/login" component={AdminLogin} />
      <AdminRoute path="/admin/dashboard">
        <AdminDashboard />
      </AdminRoute>
      <AdminRoute exact path="/admin/users">
        <AdminUsers />
      </AdminRoute>
      <AdminRoute path="/admin/users/:userId">
        <AdminUserDetail />
      </AdminRoute>
      <AdminRoute path="/admin/reports">
        <AdminReports />
      </AdminRoute>
      <Redirect from="/admin" exact to="/admin/login" />
    </Switch>
  );
}

export default App;
