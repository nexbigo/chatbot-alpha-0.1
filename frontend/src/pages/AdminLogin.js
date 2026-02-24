import React, { useState } from 'react';
import { useHistory } from 'react-router-dom';
import { adminSignIn } from '../services/adminApi';
import { setAdminToken, setAdminUser } from '../utils/adminAuth';
import './AdminLogin.css';

export default function AdminLogin() {
  const history = useHistory();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const data = await adminSignIn(email, password);
      setAdminToken(data.access_token);
      setAdminUser(data.admin);
      history.push('/admin/dashboard');
    } catch (err) {
      setError(err.response?.data?.detail || 'Sign in failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="admin-login-page">
      <div className="admin-login-card">
        <h1>Admin Sign in</h1>
        <p className="admin-login-subtitle">Manager access only</p>
        <form onSubmit={handleSubmit}>
          {error && <div className="admin-login-error">{error}</div>}
          <label>
            Email
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              autoComplete="email"
              placeholder="admin@example.com"
            />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              autoComplete="current-password"
            />
          </label>
          <button type="submit" disabled={loading}>
            {loading ? 'Signing in…' : 'Sign in'}
          </button>
        </form>
        <a href="/" className="admin-login-back">← Back to Chat</a>
      </div>
    </div>
  );
}
