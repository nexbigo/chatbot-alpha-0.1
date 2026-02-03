import React, { useState } from 'react';
import './AuthModal.css';
import { FiX } from 'react-icons/fi';

function AuthModal({ mode, onClose, onSuccess }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const isRegister = mode === 'register';

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      if (isRegister) {
        await onSuccess('register', { email, password, name: name || undefined });
      } else {
        await onSuccess('signin', { email, password });
      }
      onClose();
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(Array.isArray(detail) ? detail.map((d) => d.msg || d).join(', ') : detail || err.message || 'Something went wrong');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-modal-overlay" onClick={onClose} role="presentation">
      <div className="auth-modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
        <div className="auth-modal-header">
          <h2>{isRegister ? 'Create account' : 'Sign in'}</h2>
          <button type="button" className="auth-modal-close" onClick={onClose} aria-label="Close">
            <FiX />
          </button>
        </div>
        <form onSubmit={handleSubmit} className="auth-modal-form">
          {error && <div className="auth-modal-error">{error}</div>}
          <label className="auth-modal-label">
            Email
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              autoComplete="email"
              className="auth-modal-input"
            />
          </label>
          {isRegister && (
            <label className="auth-modal-label">
              Name (optional)
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                autoComplete="name"
                className="auth-modal-input"
              />
            </label>
          )}
          <label className="auth-modal-label">
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={6}
              autoComplete={isRegister ? 'new-password' : 'current-password'}
              className="auth-modal-input"
            />
          </label>
          <button type="submit" className="auth-modal-submit" disabled={loading}>
            {loading ? 'Please wait...' : isRegister ? 'Register' : 'Sign in'}
          </button>
        </form>
      </div>
    </div>
  );
}

export default AuthModal;
