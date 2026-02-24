import React, { useState, useEffect } from 'react';
import { useHistory } from 'react-router-dom';
import { getMe, subscribeUser } from '../services/api';
import { SUBSCRIPTION_PLANS, getPlanById } from '../config/subscriptionPlans';
import './SubscriptionPage.css';

function addMonths(date, months) {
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
}

export default function SubscriptionPage() {
  const history = useHistory();
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [submittingPlan, setSubmittingPlan] = useState(null);

  useEffect(() => {
    getMe()
      .then((data) => setUser(data))
      .catch(() => setError('You must be signed in to manage your subscription.'))
      .finally(() => setLoading(false));
  }, []);

  const handleSubscribe = async (planId) => {
    setSubmittingPlan(planId);
    setError(null);
    try {
      const res = await subscribeUser(planId);
      setUser(res.user);
    } catch (err) {
      setError(err.response?.data?.detail || 'Subscription failed');
    } finally {
      setSubmittingPlan(null);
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

  let activePlan = null;
  let expiresAt = null;
  let daysLeft = null;
  if (isSubscribed && user.subscription_started_at && user.subscription_plan) {
    activePlan = getPlanById(user.subscription_plan);
    if (activePlan) {
      const start = new Date(user.subscription_started_at);
      expiresAt = addMonths(start, activePlan.months);
      const now = new Date();
      const diffMs = expiresAt.getTime() - now.getTime();
      daysLeft = Math.max(0, Math.ceil(diffMs / (1000 * 60 * 60 * 24)));
    }
  }

  // Token usage summary (used / limit / remaining)
  const usedTokens =
    typeof user.tokens_used === 'number' && !Number.isNaN(user.tokens_used)
      ? user.tokens_used
      : 0;
  const apiTokenLimit =
    typeof user.token_limit === 'number' && !Number.isNaN(user.token_limit)
      ? user.token_limit
      : null;

  let tokenLimit = apiTokenLimit;
  if (tokenLimit == null) {
    if (isSubscribed && activePlan) {
      tokenLimit = activePlan.tokens;
    } else {
      // Free plan / guest-equivalent cap
      tokenLimit = 100;
    }
  }

  const tokensRemaining =
    typeof user.tokens_remaining === 'number' && !Number.isNaN(user.tokens_remaining)
      ? user.tokens_remaining
      : Math.max(0, tokenLimit - usedTokens);

  return (
    <div className="subscription-page">
      <div className="subscription-card">
        <h1>Subscription</h1>
        {error && <div className="subscription-error">{error}</div>}
        <p className="subscription-user">
          Signed in as <strong>{user.email}</strong>
        </p>
        {isSubscribed && activePlan ? (
          <>
            <p className="subscription-status subscribed">
              You are on the <strong>{activePlan.label}</strong> plan.
            </p>
            {expiresAt && (
              <p className="subscription-meta">
                Subscription ends on{' '}
                {expiresAt.toLocaleDateString()} ({daysLeft} days remaining)
              </p>
            )}
          </>
        ) : (
          <>
            <p className="subscription-status">
              Your current plan is <strong>free</strong> with{' '}
              <strong>100 tokens</strong> per account.
            </p>
          </>
        )}

        <p className="subscription-meta">
          Tokens used:{' '}
          <strong>{usedTokens.toLocaleString()}</strong> /{' '}
          <strong>{tokenLimit.toLocaleString()}</strong> (
          <strong>{tokensRemaining.toLocaleString()}</strong> remaining)
        </p>

        <h2 className="subscription-plans-title">
          {isSubscribed ? 'Change or extend your plan' : 'Choose a subscription plan'}
        </h2>
        <div className="subscription-plans">
          {SUBSCRIPTION_PLANS.map((plan) => (
            <div
              key={plan.id}
              className={`subscription-plan-card${
                user.subscription_plan === plan.id ? ' current' : ''
              }`}
            >
              <h3>{plan.label}</h3>
              <p className="subscription-plan-price">${plan.priceUsd} USD</p>
              <p className="subscription-plan-meta">
                {plan.tokens.toLocaleString()} tokens · {plan.months}{' '}
                {plan.months === 1 ? 'month' : 'months'}
              </p>
              <button
                type="button"
                className="subscription-upgrade-btn"
                onClick={() => handleSubscribe(plan.id)}
                disabled={submittingPlan === plan.id}
              >
                {submittingPlan === plan.id
                  ? 'Processing…'
                  : isSubscribed
                    ? 'Redeem / Extend'
                    : 'Subscribe'}
              </button>
            </div>
          ))}
        </div>
        <button
          type="button"
          onClick={() => history.push('/')}
          className="subscription-secondary-btn"
        >
          Back to chat
        </button>
      </div>
    </div>
  );
}

