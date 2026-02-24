import React, { useState, useEffect } from 'react';
import { useParams, useHistory } from 'react-router-dom';
import {
  getAdminUserDetail,
  getAdminSessionMessages,
  getAdminAttachmentBlobUrl,
  searchAdminConversations,
} from '../services/adminApi';
import AdminLayout from '../components/admin/AdminLayout';
import './AdminUserDetail.css';

export default function AdminUserDetail() {
  const { userId } = useParams();
  const history = useHistory();
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [expandedSession, setExpandedSession] = useState(null);
  const [messages, setMessages] = useState(null);
  const [expandedMessages, setExpandedMessages] = useState({});
  const [searchText, setSearchText] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchError, setSearchError] = useState(null);

  useEffect(() => {
    getAdminUserDetail(userId)
      .then(setDetail)
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load user'))
      .finally(() => setLoading(false));
  }, [userId]);

  const loadSessionMessages = (sessionId) => {
    if (expandedSession === sessionId && messages) {
      setExpandedSession(null);
      setMessages(null);
      return;
    }
    setExpandedSession(sessionId);
    getAdminSessionMessages(userId, sessionId)
      .then(setMessages)
      .catch(() => setMessages([]));
  };

  const toggleMessageExpand = (id) => {
    setExpandedMessages((prev) => ({
      ...prev,
      [id]: !prev[id],
    }));
  };

  const handleSearch = async (e) => {
    if (e) e.preventDefault();
    const q = searchText.trim();
    if (!q) {
      setSearchResults([]);
      setSearchError(null);
      return;
    }
    setSearchLoading(true);
    setSearchError(null);
    try {
      const results = await searchAdminConversations(q, Number(userId), 50, 0);
      setSearchResults(results || []);
    } catch (err) {
      setSearchError(err.response?.data?.detail || 'Search failed');
    } finally {
      setSearchLoading(false);
    }
  };

  if (loading) {
    return (
      <AdminLayout>
        <p>Loading user…</p>
      </AdminLayout>
    );
  }

  if (error || !detail) {
    return (
      <AdminLayout>
        <div className="admin-error">{error || 'User not found'}</div>
        <button type="button" onClick={() => history.push('/admin/users')}>← Back to Users</button>
      </AdminLayout>
    );
  }

  const u = detail.user;
  return (
    <AdminLayout>
      <button type="button" className="admin-back-btn" onClick={() => history.push('/admin/users')}>
        ← Back to Users
      </button>
      <h1 className="admin-page-title">User #{u.id}</h1>
      <form className="admin-search-form" onSubmit={handleSearch}>
        <label>
          Search in conversations
          <input
            type="text"
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            placeholder="Word or sentence…"
          />
        </label>
        <button type="submit" disabled={searchLoading}>
          {searchLoading ? 'Searching…' : 'Search'}
        </button>
      </form>
      {searchError && <div className="admin-error">{searchError}</div>}
      {searchResults.length > 0 && (
        <div className="admin-card admin-search-results">
          <h2 className="admin-card-title">Search results ({searchResults.length})</h2>
          <ul className="admin-search-list">
            {searchResults.map((r) => (
              <li key={r.message_id}>
                <div className="admin-search-meta">
                  <span className="admin-search-session" title={r.session_id}>
                    Session: {r.session_title || r.session_id.slice(0, 8)}
                  </span>
                  <span className="admin-search-role">{r.role}</span>
                  <span className="admin-search-time">
                    {r.created_at ? new Date(r.created_at).toLocaleString() : ''}
                  </span>
                </div>
                <div className="admin-search-snippet">{r.snippet}</div>
              </li>
            ))}
          </ul>
        </div>
      )}
      <div className="admin-detail-grid">
        <div className="admin-card">
          <h2 className="admin-card-title">Profile</h2>
          <dl className="admin-dl">
            <dt>Email</dt><dd>{u.email || '-'}</dd>
            <dt>Name</dt><dd>{u.name || '-'}</dd>
            <dt>Guest</dt><dd>{u.is_guest ? 'Yes' : 'No'}</dd>
            <dt>Subscription plan</dt><dd>{u.subscription_plan || 'free'}</dd>
            <dt>Subscription started</dt><dd>{u.subscription_started_at ? new Date(u.subscription_started_at).toLocaleDateString() : '-'}</dd>
            <dt>Subscription ends</dt><dd>{u.subscription_ends_at ? new Date(u.subscription_ends_at).toLocaleDateString() : '-'}</dd>
            <dt>Tokens used</dt><dd>{detail.tokens_used}</dd>
            <dt>Tokens remaining</dt><dd>{detail.tokens_remaining != null ? detail.tokens_remaining : 'N/A'}</dd>
            <dt>Last login</dt><dd>{u.last_login_at ? new Date(u.last_login_at).toLocaleString() : '-'}</dd>
            <dt>Created</dt><dd>{u.created_at ? new Date(u.created_at).toLocaleString() : '-'}</dd>
          </dl>
        </div>
        <div className="admin-card">
          <h2 className="admin-card-title">Reactions summary</h2>
          {detail.reactions_summary && detail.reactions_summary.length > 0 ? (
            <ul className="admin-reactions-list">
              {detail.reactions_summary.map((r) => (
                <li key={r.reaction_type}><strong>{r.reaction_type}</strong>: {r.count}</li>
              ))}
            </ul>
          ) : (
            <p>No reactions</p>
          )}
        </div>
      </div>
      <div className="admin-card">
        <h2 className="admin-card-title">Conversations ({detail.sessions?.length || 0})</h2>
        {detail.sessions && detail.sessions.length > 0 ? (
          <table className="admin-table">
            <thead>
              <tr>
                <th>Session</th>
                <th>Title</th>
                <th>Messages</th>
                <th>Updated</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {detail.sessions.map((s) => (
                <React.Fragment key={s.id}>
                  <tr>
                    <td><code>{s.id.slice(0, 8)}…</code></td>
                    <td>{s.title}</td>
                    <td>{s.message_count}</td>
                    <td>{s.updated_at ? new Date(s.updated_at).toLocaleString() : '-'}</td>
                    <td>
                      <button
                        type="button"
                        className="admin-link-btn"
                        onClick={() => loadSessionMessages(s.id)}
                      >
                        {expandedSession === s.id ? 'Hide messages' : 'View messages'}
                      </button>
                    </td>
                  </tr>
                  {expandedSession === s.id && messages && (
                    <tr>
                      <td colSpan="5" className="admin-messages-cell">
                        <div className="admin-messages-list">
                          {messages.map((m) => (
                            <div key={m.id} className={`admin-msg admin-msg-${m.role}`}>
                              <span className="admin-msg-role">{m.role}</span>
                              <pre className="admin-msg-content">
                                {(expandedMessages[m.id] && m.full_content) ? m.full_content : m.content}
                              </pre>
                              {m.full_content && m.full_content.length > (m.content ? m.content.length : 0) && (
                                <button
                                  type="button"
                                  className="admin-msg-more-btn"
                                  onClick={() => toggleMessageExpand(m.id)}
                                >
                                  {expandedMessages[m.id] ? 'Show less' : 'More'}
                                </button>
                              )}
                              {m.attachments && m.attachments.length > 0 && (
                                <div className="admin-msg-attachments">
                                  <span className="admin-msg-attachments-label">Attachments:</span>
                                  <ul>
                                    {m.attachments.map((att) => (
                                      <li key={att.id}>
                                        <button
                                          type="button"
                                          className="admin-attachment-link"
                                          onClick={async () => {
                                            try {
                                              const url = await getAdminAttachmentBlobUrl(att.id);
                                              window.open(url, '_blank', 'noopener,noreferrer');
                                            } catch (e) {
                                              // eslint-disable-next-line no-alert
                                              alert('Failed to open attachment');
                                            }
                                          }}
                                        >
                                          {att.filename}
                                        </button>
                                      </li>
                                    ))}
                                  </ul>
                                </div>
                              )}
                              <span className="admin-msg-meta">{m.created_at} {m.model ? `· ${m.model}` : ''}</span>
                            </div>
                          ))}
                        </div>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              ))}
            </tbody>
          </table>
        ) : (
          <p>No conversations</p>
        )}
      </div>
    </AdminLayout>
  );
}
