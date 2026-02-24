import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { getAdminUsers } from '../services/adminApi';
import AdminLayout from '../components/admin/AdminLayout';
import './AdminUsers.css';

export default function AdminUsers() {
  const [users, setUsers] = useState([]);
  const [total, setTotal] = useState(0);
  const [filter, setFilter] = useState('all'); // all | guest | subscribed
  const [query, setQuery] = useState('');
  const [plan, setPlan] = useState('');
  const [minTokens, setMinTokens] = useState('');
  const [maxTokens, setMaxTokens] = useState('');
  const [page, setPage] = useState(0);
  const pageSize = 50;
  const [sortBy, setSortBy] = useState('');
  const [sortDir, setSortDir] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState(null);

  const loadUsers = async (reset, currentPage) => {
    const offset = currentPage * pageSize;
    if (reset) {
      setLoading(true);
    } else {
      setLoadingMore(true);
    }
    try {
      const typeParam = filter === 'all' ? undefined : filter;
      const data = await getAdminUsers({
        type: typeParam,
        q: query || undefined,
        plan: plan || undefined,
        minTokens: minTokens !== '' ? Number(minTokens) : undefined,
        maxTokens: maxTokens !== '' ? Number(maxTokens) : undefined,
        sortBy: sortBy || undefined,
        sortDir: sortDir || undefined,
        limit: pageSize,
        offset,
      });
      const { items, total: totalCount } = data;
      setTotal(totalCount || 0);
      if (reset) {
        setUsers(items || []);
      } else {
        setUsers((prev) => {
          const existingIds = new Set(prev.map((u) => u.id));
          const merged = [...prev];
          (items || []).forEach((u) => {
            if (!existingIds.has(u.id)) merged.push(u);
          });
          return merged;
        });
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load users');
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  };

  // Reset page when filters change
  useEffect(() => {
    setPage(0);
  }, [filter, query, plan, minTokens, maxTokens, sortBy, sortDir]);

  // Load whenever page or filters change
  useEffect(() => {
    loadUsers(page === 0, page);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, filter, query, plan, minTokens, maxTokens, sortBy, sortDir]);

  const canShowMore = users.length < total;

  if (error) {
    return (
      <AdminLayout>
        <div className="admin-error">{error}</div>
      </AdminLayout>
    );
  }

  return (
    <AdminLayout>
      <h1 className="admin-page-title">Users</h1>
      <div className="admin-users-filters">
        <div className="admin-users-filter-row">
          <div className="admin-users-filter-group">
            <span className="admin-users-filter-label">Type</span>
            <div className="admin-users-type-buttons">
              <button
                type="button"
                className={filter === 'all' ? 'active' : ''}
                onClick={() => setFilter('all')}
              >
                All
              </button>
              <button
                type="button"
                className={filter === 'guest' ? 'active' : ''}
                onClick={() => setFilter('guest')}
              >
                Guests
              </button>
              <button
                type="button"
                className={filter === 'subscribed' ? 'active' : ''}
                onClick={() => setFilter('subscribed')}
              >
                Subscribed
              </button>
            </div>
          </div>
          <div className="admin-users-filter-group">
            <span className="admin-users-filter-label">Email / Name</span>
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter by email or name"
            />
          </div>
          <div className="admin-users-filter-group">
            <span className="admin-users-filter-label">Plan</span>
            <input
              type="text"
              value={plan}
              onChange={(e) => setPlan(e.target.value)}
              placeholder="e.g. free, premium"
            />
          </div>
          <div className="admin-users-filter-group">
            <span className="admin-users-filter-label">Tokens (guest)</span>
            <div className="admin-users-token-range">
              <input
                type="number"
                min="0"
                value={minTokens}
                onChange={(e) => setMinTokens(e.target.value)}
                placeholder="Min"
              />
              <span>–</span>
              <input
                type="number"
                min="0"
                value={maxTokens}
                onChange={(e) => setMaxTokens(e.target.value)}
                placeholder="Max"
              />
            </div>
          </div>
        </div>
      </div>
      <div className="admin-card">
        {loading ? (
          <p>Loading users…</p>
        ) : (
          <table className="admin-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Email</th>
                <th>Name</th>
                <th>Type</th>
                <th>Plan</th>
                <th>
                  Tokens
                  <button
                    type="button"
                    className="admin-sort-btn"
                    onClick={() => {
                      setSortBy('tokens');
                      // setSortDir((prev) => (prev === 'asc' ? 'desc' : 'asc'));
                      setSortDir((prev) => {
                        if (!prev) return 'desc';
                        return prev === 'asc' ? null : 'asc';
                      })  
                    }}
                  >
                    {sortBy === 'tokens' && sortDir === 'asc' ? '↑' : sortDir === 'desc' ? '↓' : '↕'}
                  </button>
                </th>
                <th>Sessions</th>
                <th>Sub. start</th>
                <th>Sub. end</th>
                <th>Last login</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td>{u.id}</td>
                  <td>{u.email || '-'}</td>
                  <td>{u.name || (!u.email && !u.name ? `Guest ${u.id}` : '-')}</td>
                  <td>
                    <span className={`admin-badge ${u.is_guest ? 'guest' : u.subscription_plan && u.subscription_plan !== 'free' ? 'subscribed' : 'free'}`}>
                      {u.is_guest ? 'Guest' : u.subscription_plan === 'free' || !u.subscription_plan ? 'Free' : 'Subscribed'}
                    </span>
                  </td>
                  <td>{u.subscription_plan || 'free'}</td>
                  <td>
                    {u.tokens_remaining != null
                      ? `${u.tokens_used} / ${u.tokens_remaining}`
                      : '-'}
                  </td>
                  <td>{u.session_count}</td>
                  <td>{u.subscription_started_at ? new Date(u.subscription_started_at).toLocaleDateString() : '-'}</td>
                  <td>{u.subscription_ends_at ? new Date(u.subscription_ends_at).toLocaleDateString() : '-'}</td>
                  <td>{u.last_login_at ? new Date(u.last_login_at).toLocaleString() : '-'}</td>
                  <td>
                    <Link to={`/admin/users/${u.id}`} className="admin-link">View</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {!loading && users.length === 0 && <p className="admin-empty">No users found.</p>}
        {!loading && users.length > 0 && (
          <div className="admin-users-footer">
            <span className="admin-users-count">
              Showing {users.length} of {total} users
            </span>
            {canShowMore && (
              <button
                type="button"
                className="admin-users-more"
                onClick={() => setPage((p) => p + 1)}
                disabled={loadingMore}
              >
                {loadingMore ? 'Loading…' : 'Show more'}
              </button>
            )}
          </div>
        )}
      </div>
    </AdminLayout>
  );
}
