import React from 'react';
import { Link, useHistory } from 'react-router-dom';
import { getAdminUser, clearAdminAuth } from '../../utils/adminAuth';
import './AdminLayout.css';

export default function AdminLayout({ children }) {
  const history = useHistory();
  const admin = getAdminUser();

  const handleLogout = () => {
    clearAdminAuth();
    history.push('/admin/login');
  };

  return (
    <div className="admin-layout">
      <aside className="admin-sidebar">
        <div className="admin-sidebar-header">
          <h2>Admin</h2>
          {admin && <span className="admin-sidebar-email" title={admin.email}>{admin.email}</span>}
        </div>
        <nav className="admin-nav">
          <Link to="/admin/dashboard" className="admin-nav-link">Dashboard</Link>
          <Link to="/admin/users" className="admin-nav-link">Users</Link>
          <Link to="/admin/reports" className="admin-nav-link">Reports</Link>
        </nav>
        <div className="admin-sidebar-footer">
          <a href="/" className="admin-nav-link">← Back to Chat</a>
          <button type="button" className="admin-logout" onClick={handleLogout}>Sign out</button>
        </div>
      </aside>
      <main className="admin-main">{children}</main>
    </div>
  );
}
