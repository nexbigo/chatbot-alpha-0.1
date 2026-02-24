import React, { useState, useEffect } from 'react';
import { useHistory } from 'react-router-dom';
import { getMe, subscribeUser } from '../services/api';
import './SubscriptionPage.css';

export default function SubscriptionPage() {
  const history = useHistory();
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    getMe()
      .then((data) => setUser(data))
      .catch(() => setError('You must be signed in to manage your subscription.'))
      .finally(() => setLoading(false));
  }, []);

  const handleSubscribe = async () => {
    setSubmitting(true);
    setError(null);
    try {
      const res = await subscribeUser();
      setUser(res.user);
    } catch (err) {
      setError(err.response?.data?.detail || 'Subscription failed');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="subscription-page">
        <div className="subscription-card">
          <p>Loading…</p>
        </div>
      </div>
    );
  }

  if (!user || user.is_guest) {
    return (
      <div className="subscription-page">
        <div className="subscription-card">
          <h1>Subscription</h1>
          <p>You must sign in with an account before subscribing.</p>
          <button type="button" onClick={() => history.push('/')}>
            Back to chat
          </button>
        </div>
      </div>
    );
  }

  const isSubscribed =
    (user.subscription_plan || '').toLowerCase() !== '' &&
    (user.subscription_plan || '').toLowerCase() !== 'free';

  return (
    <div className="subscription-page">
      <div className="subscription-card">
        <h1>Subscription</h1>
        {error && <div className="subscription-error">{error}</div>}
        <p className="subscription-user">
          Signed in as <strong>{user.email}</strong>
        </p>
        {isSubscribed ? (
          <>
            <p className="subscription-status subscribed">
              You are on a <strong>{user.subscription_plan}</strong> plan.
            </p>
            {user.subscription_started_at && (
              <p className="subscription-meta">
                Started:{' '}
                {new Date(user.subscription_started_at).toLocaleDateString()}
              </p>
            )}
            <button type="button" onClick={() => history.push('/')}>
              Back to chat
            </button>
          </>
        ) : (
          <>
            <p className="subscription-status">
              Your current plan is <strong>free</strong> with{' '}
              <strong>100 tokens</strong> per account.
            </p>
            <p className="subscription-status">
              Upgrade to <strong>premium</strong> for unlimited usage.
            </p>
            <button
              type="button"
              onClick={handleSubscribe}
              disabled={submitting}
              className="subscription-upgrade-btn"
            >
              {submitting ? 'Activating…' : 'Activate subscription'}
            </button>
            <button
              type="button"
              onClick={() => history.push('/')}
              className="subscription-secondary-btn"
            >
              Back to chat
            </button>
          </>
        )}
      </div>
    </div>
  );
}

