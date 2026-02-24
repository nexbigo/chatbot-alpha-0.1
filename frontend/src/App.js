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
import { getPlanById } from './config/subscriptionPlans';

function ChatApp() {
  const [sessions, setSessions] = useState([]);
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [selectedModel, setSelectedModel] = useState(() => {
    try {
      return localStorage.getItem('chatbot_selected_model') || 'qwen3-software';
    } catch {
      return 'qwen3-software';
    }
  });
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

  useEffect(() => {
    // Default to closed sidebar on mobile screens
    if (window.innerWidth <= 768) {
      setSidebarOpen(false);
    }
  }, []);

  const loadSessions = async (selectFirst = false) => {
    try {
      const data = await getSessions();
      setSessions(data);
      if (data.length === 0) {
        setCurrentSessionId(null);
        try {
          localStorage.removeItem('chatbot_current_session_id');
        } catch {
          // ignore
        }
        return;
      }

      let storedId = null;
      try {
        storedId = localStorage.getItem('chatbot_current_session_id');
      } catch {
        storedId = null;
      }

      const hasStored = storedId && data.some((s) => s.id === storedId);
      if (hasStored) {
        setCurrentSessionId(storedId);
      } else if (selectFirst || !currentSessionId) {
        const firstId = data[0].id;
        setCurrentSessionId(firstId);
        try {
          localStorage.setItem('chatbot_current_session_id', firstId);
        } catch {
          // ignore
        }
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
    try {
      localStorage.removeItem('chatbot_current_session_id');
    } catch {
      // ignore
    }
    loadSessions(true);
  };

  const handleNewChat = async () => {
    setCurrentSessionId(null);
    try {
      localStorage.removeItem('chatbot_current_session_id');
    } catch {
      // ignore
    }
    setSidebarOpen(true);
  };

  const handleSessionSelect = (sessionId) => {
    setCurrentSessionId(sessionId);
    try {
      localStorage.setItem('chatbot_current_session_id', sessionId);
    } catch {
      // ignore
    }
  };

  const handleSessionCreated = (newSession) => {
    setSessions([newSession, ...sessions]);
    setCurrentSessionId(newSession.id);
    try {
      localStorage.setItem('chatbot_current_session_id', newSession.id);
    } catch {
      // ignore
    }
  };

  const handleModelChange = (modelId) => {
    setSelectedModel(modelId);
    try {
      localStorage.setItem('chatbot_selected_model', modelId);
    } catch {
      // ignore
    }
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
            onModelChange={handleModelChange}
          />
          <div className="header-auth">
            {user && !user.is_guest ? (
              <>
                <span className="header-user-email" title={user.email}>{user.email}</span>
                {(() => {
                  const planId = (user.subscription_plan || '').toLowerCase();
                  const isSubscribed = planId !== '' && planId !== 'free';
                  if (!isSubscribed || !user.subscription_started_at) return null;
                  const plan = getPlanById(user.subscription_plan);
                  if (!plan) return null;
                  const start = new Date(user.subscription_started_at);
                  const expires = (function addMonths(date, months) {
                    const d = new Date(date.getTime());
                    const year = d.getFullYear();
                    const month = d.getMonth();
                    const day = d.getDate();
                    const targetMonth = month + months;
                    const targetYear = year + Math.floor(targetMonth / 12);
                    const finalMonth = ((targetMonth % 12) + 12) % 12;
                    const result = new Date(targetYear, finalMonth, 1);
                    const lastDayOfMonth = new Date(targetYear, finalMonth + 1, 0).getDate();
                    result.setDate(Math.min(day, lastDayOfMonth));
                    return result;
                  })(start, plan.months);
                  const now = new Date();
                  const diffMs = expires.getTime() - now.getTime();
                  const daysLeft = Math.max(0, Math.ceil(diffMs / (1000 * 60 * 60 * 24)));
                  return (
                    <Link to="/subscribe" className="header-plan-badge">
                      Premium · {daysLeft}d left
                    </Link>
                  );
                })()}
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
