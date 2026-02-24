import React from 'react';
import { Redirect, Route } from 'react-router-dom';
import { getAdminToken } from '../../utils/adminAuth';

/**
 * Protects admin routes: redirect to /admin/login if no admin token.
 */
export default function AdminRoute({ children, ...rest }) {
  const hasToken = !!getAdminToken();
  return (
    <Route
      {...rest}
      render={({ location }) =>
        hasToken ? (
          children
        ) : (
          <Redirect to={{ pathname: '/admin/login', state: { from: location } }} />
        )
      }
    />
  );
}
