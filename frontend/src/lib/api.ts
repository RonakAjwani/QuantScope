import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:8000/api',
  timeout: 120000, // 2min for ML training
});

// ─── Data Pipeline ───
export const searchTicker = (q: string) =>
  api.get('/data/search', { params: { q } }).then(r => r.data.results || []);

export const fetchOHLCV = (ticker: string, period = '1y') =>
  api.get(`/data/ohlcv/${ticker}`, { params: { period } }).then(r => r.data);

export const fetchEDA = (ticker: string) =>
  api.get(`/data/eda/${ticker}`).then(r => r.data);

export const fetchACF = (ticker: string) =>
  api.get(`/data/acf/${ticker}`).then(r => r.data);

export const fetchDistribution = (ticker: string) =>
  api.get(`/data/distribution/${ticker}`).then(r => r.data);

export const fetchQuality = (ticker: string) =>
  api.get(`/data/quality/${ticker}`).then(r => r.data);

export const fetchOutliers = (ticker: string) =>
  api.get(`/data/outliers/${ticker}`).then(r => r.data);

export const fetchMarketInfo = (ticker: string) =>
  api.get(`/data/market-info/${ticker}`).then(r => r.data);

// ─── Feature Engineering ───
export const generateFeatures = (ticker: string) =>
  api.post('/features/generate', null, { params: { ticker } }).then(r => r.data);

export const fetchFeatureMetadata = () =>
  api.get('/features/metadata').then(r => r.data);

export const fetchCorrelation = (ticker: string, method = 'pearson') =>
  api.get(`/features/correlation/${ticker}`, { params: { method } }).then(r => r.data);

export const fetchImportance = (ticker: string) =>
  api.get(`/features/importance/${ticker}`).then(r => r.data);

export const fetchPCA = (ticker: string, n_components = 5) =>
  api.get(`/features/pca/${ticker}`, { params: { n_components } }).then(r => r.data);

// ─── ML Signals ───
export const trainModel = (body: Record<string, unknown>) =>
  api.post('/signals/train', body).then(r => r.data);

export const compareModels = (body: Record<string, unknown>) =>
  api.post('/signals/compare', body).then(r => r.data);

export const fetchAnomalies = (ticker: string, contamination = 0.05) =>
  api.get(`/signals/anomalies/${ticker}`, { params: { contamination } }).then(r => r.data);

// ─── Backtesting ───
export const runBacktest = (body: Record<string, unknown>) =>
  api.post('/backtest/run', body).then(r => r.data);

// ─── Forecasting ───
export const runForecast = (body: Record<string, unknown>) =>
  api.post('/forecast/run', body).then(r => r.data);

export const fetchDecomposition = (ticker: string, period = 21) =>
  api.get(`/forecast/decomposition/${ticker}`, { params: { period } }).then(r => r.data);

export default api;
