export const SUBSCRIPTION_PLANS = [
  {
    id: 'month_1',
    label: '1 month',
    months: 1,
    tokens: 3000,
    priceUsd: 20,
  },
  {
    id: 'month_3',
    label: '3 months',
    months: 3,
    tokens: 10000,
    priceUsd: 60,
  },
  {
    id: 'month_6',
    label: '6 months',
    months: 6,
    tokens: 22000,
    priceUsd: 120,
  },
  {
    id: 'year_1',
    label: '1 year',
    months: 12,
    tokens: 45000,
    priceUsd: 240,
  },
];

export const getPlanById = (id) =>
  SUBSCRIPTION_PLANS.find((p) => p.id === id) || null;

