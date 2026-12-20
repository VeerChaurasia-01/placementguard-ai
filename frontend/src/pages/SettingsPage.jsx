import React, { useEffect, useState } from 'react';
import {
  Activity,
  CheckCircle2,
  Cpu,
  Database,
  KeyRound,
  Loader2,
  Save,
  ShieldCheck,
  XCircle,
} from 'lucide-react';
import { useToast } from '../components/Toast';
import {
  extractError,
  getHealth,
  getSettings,
  testGroqConnection,
  updateSettings,
} from '../services/api';

export const SettingsPage = () => {
  const [settingsData, setSettingsData] = useState(null);
  const [healthData, setHealthData] = useState(null);
  const [loading, setLoading] = useState(true);

  const [apiKey, setApiKey] = useState('');
  const [model, setModel] = useState('');
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState(null);

  const toast = useToast();

  const loadAll = async () => {
    setLoading(true);
    try {
      const [s, h] = await Promise.all([getSettings(), getHealth()]);
      setSettingsData(s);
      setHealthData(h);
      setModel(s?.groq?.model || '');
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setTestResult(null);
    try {
      const payload = { groq_model: model.trim() };
      if (apiKey.trim()) payload.groq_api_key = apiKey.trim();
      await updateSettings(payload);
      setApiKey(''); // Never retain entered key in browser state
      toast.success('Server configuration updated for active session.');
      await loadAll();
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setSaving(false);
    }
  };

  const handleTestConnection = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const res = await testGroqConnection();
      setTestResult({ ok: true, message: res.message });
      toast.success('Groq API connection verified.');
    } catch (err) {
      const msg = extractError(err);
      setTestResult({ ok: false, message: msg });
      toast.error(msg);
    } finally {
      setTesting(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-400">
        <Loader2 className="h-6 w-6 animate-spin mr-2" /> Loading settings...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900 tracking-tight">Settings &amp; Health</h1>
        <p className="text-sm text-slate-500 mt-1">
          Configure Groq LLM settings securely on the backend and monitor FAISS index health.
        </p>
      </div>

      {/* Groq Configuration Card */}
      <form onSubmit={handleSave} className="pg-card p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
              <KeyRound className="h-5 w-5" />
            </span>
            <div>
              <h2 className="text-base font-bold text-navy-900">Groq API Configuration</h2>
              <p className="text-xs text-slate-500">
                API keys are stored only on the server and never returned to the browser.
              </p>
            </div>
          </div>
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${
              settingsData?.groq?.configured
                ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                : 'bg-amber-50 text-amber-800 border-amber-200'
            }`}
          >
            {settingsData?.groq?.configured ? (
              <CheckCircle2 className="h-3.5 w-3.5" />
            ) : (
              <XCircle className="h-3.5 w-3.5" />
            )}
            {settingsData?.groq?.configured ? 'Key Configured' : 'Key Missing'}
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
              Groq API Key (server-side override)
            </label>
            <input
              type="password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="Leave blank to keep existing backend key"
              className="pg-input"
              autoComplete="new-password"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
              Groq Model
            </label>
            <input
              type="text"
              value={model}
              onChange={(e) => setModel(e.target.value)}
              placeholder="llama-3.3-70b-versatile"
              className="pg-input"
            />
          </div>
        </div>

        {testResult && (
          <div
            className={`rounded-xl border px-4 py-3 text-xs font-medium flex items-center gap-2 ${
              testResult.ok
                ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                : 'bg-red-50 border-red-200 text-red-800'
            }`}
          >
            {testResult.ok ? (
              <CheckCircle2 className="h-4 w-4 shrink-0" />
            ) : (
              <XCircle className="h-4 w-4 shrink-0" />
            )}
            <span>{testResult.message}</span>
          </div>
        )}

        <div className="flex flex-wrap justify-end gap-2.5">
          <button
            type="button"
            onClick={handleTestConnection}
            disabled={testing}
            className="pg-btn-secondary"
          >
            {testing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Activity className="h-4 w-4" />}
            Test Groq Connection
          </button>
          <button type="submit" disabled={saving} className="pg-btn-primary">
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save Settings
          </button>
        </div>
      </form>

      {/* Diagnostics Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="pg-card p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-navy-900">
            <ShieldCheck className="h-4 w-4 text-emerald-600" />
            Backend Health
          </div>
          <div className="space-y-1.5 text-xs">
            <div className="flex justify-between">
              <span className="text-slate-500">Status</span>
              <span className="font-semibold text-emerald-700 uppercase">
                {healthData?.status || 'unknown'}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Service</span>
              <span className="font-semibold text-navy-900">{healthData?.service}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Max Upload</span>
              <span className="font-semibold text-navy-900">
                {settingsData?.upload?.max_upload_mb} MB
              </span>
            </div>
          </div>
        </div>

        <div className="pg-card p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-navy-900">
            <Database className="h-4 w-4 text-brand-600" />
            FAISS Vector Index
          </div>
          <div className="space-y-1.5 text-xs">
            <div className="flex justify-between">
              <span className="text-slate-500">State</span>
              <span className="font-semibold text-navy-900">
                {settingsData?.index?.vector_store_ready ? 'Ready' : 'Empty'}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Documents</span>
              <span className="font-semibold text-navy-900">
                {settingsData?.index?.document_count ?? 0}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Embedded Chunks</span>
              <span className="font-semibold text-navy-900">
                {settingsData?.index?.total_chunks ?? 0}
              </span>
            </div>
          </div>
        </div>

        <div className="pg-card p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-navy-900">
            <Cpu className="h-4 w-4 text-navy-700" />
            Embeddings &amp; Chunking
          </div>
          <div className="space-y-1.5 text-xs">
            <div className="flex justify-between gap-2">
              <span className="text-slate-500 shrink-0">Model</span>
              <span className="font-semibold text-navy-900 truncate">
                {settingsData?.embeddings?.model?.split('/').pop()}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Chunk Size</span>
              <span className="font-semibold text-navy-900">
                {settingsData?.embeddings?.chunk_size}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Top-K Retrieval</span>
              <span className="font-semibold text-navy-900">
                {settingsData?.embeddings?.top_k}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
