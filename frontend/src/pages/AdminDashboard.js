import React, { useState, useEffect } from 'react';
import { getDashboardStats } from '../services/adminApi';
import AdminLayout from '../components/admin/AdminLayout';
import './AdminDashboard.css';

export default function AdminDashboard() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [windowDays, setWindowDays] = useState(7);
  const [sortDir, setSortDir] = useState(null); // null = by date, else 'asc' | 'desc'

  const loadStats = async (days) => {
    setLoading(true);
    try {
      const data = await getDashboardStats(days);
      setStats(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load dashboard');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStats(windowDays);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [windowDays]);

  if (loading) {
    return (
      <AdminLayout>
        <p>Loading dashboard…</p>
      </AdminLayout>
    );
  }

  if (error) {
    return (
      <AdminLayout>
        <div className="admin-error">{error}</div>
      </AdminLayout>
    );
  }

  const history = sortDir
    ? (stats.requests_history || []).slice().sort((a, b) => {
        if (sortDir === 'asc') return a.count - b.count;
        if (sortDir === 'desc') return b.count - a.count;
        return 0;
      })
    : stats.requests_history || [];

  return (
    <AdminLayout>
      <h1 className="admin-page-title">Dashboard</h1>
      <div className="admin-dashboard-window">
        <span>Requests window:</span>
        <button
          type="button"
          className={windowDays === 7 ? 'active' : ''}
          onClick={() => setWindowDays(7)}
        >
          Past 7 days
        </button>
        <button
          type="button"
          className={windowDays === 30 ? 'active' : ''}
          onClick={() => setWindowDays(30)}
        >
          Past month
        </button>
        <button
          type="button"
          className={windowDays === 365 ? 'active' : ''}
          onClick={() => setWindowDays(365)}
        >
          Past year
        </button>
      </div>
      <div className="admin-dashboard-grid">
        <div className="admin-stat-card">
          <span className="admin-stat-label">Signed-in users</span>
          <span className="admin-stat-value">{stats.total_signed_in_users}</span>
        </div>
        <div className="admin-stat-card">
          <span className="admin-stat-label">Guest users</span>
          <span className="admin-stat-value">{stats.total_guest_users}</span>
        </div>
        <div className="admin-stat-card">
          <span className="admin-stat-label">Subscription users</span>
          <span className="admin-stat-value">{stats.subscription_users}</span>
        </div>
        <div className="admin-stat-card">
          <span className="admin-stat-label">Requests today</span>
          <span className="admin-stat-value">{stats.requests_today}</span>
        </div>
        <div className="admin-stat-card">
          <span className="admin-stat-label">Earnings (placeholder)</span>
          <span className="admin-stat-value">${stats.earnings_placeholder.toFixed(2)}</span>
        </div>
      </div>
      <div className="admin-card">
        <h2 className="admin-card-title">
          Requests (past {stats.window_days} days)
        </h2>
        <table className="admin-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>
                User requests
                <button
                  type="button"
                  className="admin-sort-btn"
                  onClick={() =>
                    setSortDir((prev) => {
                      if (!prev) return 'desc';
                      return prev === 'asc' ? null : 'asc';
                    })
                  }
                >
                  {sortDir === 'asc' ? '↑' : sortDir === 'desc' ? '↓' : '↕'}
                </button>
              </th>
            </tr>
          </thead>
          <tbody>
            {history.map((row) => (
              <tr key={row.date}>
                <td>{row.date}</td>
                <td>{row.count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </AdminLayout>
  );
}
