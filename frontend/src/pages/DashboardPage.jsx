import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Activity,
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Database,
  FileText,
  GraduationCap,
  Loader2,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  XCircle,
} from 'lucide-react';
import { StatCard } from '../components/StatCard';
import { DecisionBadge } from '../components/Badges';
import { useToast } from '../components/Toast';
import { extractError, getDashboardStats, loadSampleDataset } from '../services/api';

export const DashboardPage = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadingSamples, setLoadingSamples] = useState(false);
  const navigate = useNavigate();
  const toast = useToast();

  const fetchStats = async () => {
    setLoading(true);
    try {
      const data = await getDashboardStats();
      setStats(data);
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleLoadSamples = async () => {
    setLoadingSamples(true);
    try {
      const res = await loadSampleDataset();
      if (res.loaded > 0) {
        toast.success(`Loaded ${res.loaded} sample documents into FAISS.`);
      } else {
        toast.info(res.messages?.join(' ') || 'Sample dataset already loaded.');
      }
      await fetchStats();
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setLoadingSamples(false);
    }
  };

  const sys = stats?.system_status;
  const groqOk = sys?.groq?.configured;
  const dbOk = sys?.vector_db?.ready;
  const idxOk = sys?.indexing?.status === 'indexed';

  return (
    <div className="space-y-6">
      {/* Welcome Header */}
      <div className="rounded-2xl bg-gradient-to-br from-navy-900 via-navy-800 to-brand-700 p-6 sm:p-7 text-white shadow-elevated flex flex-col md:flex-row md:items-center justify-between gap-5">
        <div className="space-y-1.5 max-w-2xl">
          <div className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold text-blue-100">
            <ShieldCheck className="h-3.5 w-3.5" />
            PlacementGuard AI
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">
            Smarter Placement Decisions. Backed by Evidence.
          </h1>
          <p className="text-sm text-blue-100/90 leading-relaxed">
            Verify student placement eligibility across conflicting policies, official corrections,
            drafts, and academic records—with minimal, auditable document evidence.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5 shrink-0">
          <button
            onClick={() => navigate('/eligibility')}
            className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2.5 text-sm font-semibold text-navy-900 shadow-sm hover:bg-blue-50 transition"
          >
            <ShieldCheck className="h-4 w-4 text-brand-600" />
            Quick Eligibility Check
          </button>
          <button
            onClick={fetchStats}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl bg-white/10 px-3.5 py-2.5 text-sm font-medium text-white hover:bg-white/20 transition border border-white/15"
            title="Refresh metrics"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <StatCard
          label="Uploaded Documents"
          value={stats?.total_documents ?? 0}
          icon={FileText}
          accent="blue"
          helper={`${stats?.total_chunks ?? 0} chunks indexed`}
        />
        <StatCard
          label="Student Records"
          value={stats?.total_student_records ?? 0}
          icon={GraduationCap}
          accent="navy"
          helper="Unique student IDs"
        />
        <StatCard
          label="Eligibility Checks"
          value={stats?.total_checks ?? 0}
          icon={Activity}
          accent="blue"
          helper="Saved in history"
        />
        <StatCard
          label="Eligible Students"
          value={stats?.eligible ?? 0}
          icon={CheckCircle2}
          accent="green"
        />
        <StatCard
          label="Ineligible Students"
          value={stats?.ineligible ?? 0}
          icon={XCircle}
          accent="red"
        />
        <StatCard
          label="Insufficient Info"
          value={stats?.insufficient_info ?? 0}
          icon={AlertCircle}
          accent="amber"
        />
      </div>

      {/* System Status + Quick Setup */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="pg-card p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-bold text-navy-900 uppercase tracking-wider">
              System Status
            </h2>
            <span className="text-xs text-slate-400">Live backend state</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-xs font-semibold text-slate-500">Groq LLM</span>
                <span
                  className={`h-2.5 w-2.5 rounded-full ${
                    groqOk ? 'bg-emerald-500' : 'bg-amber-500'
                  }`}
                />
              </div>
              <div className="text-sm font-bold text-navy-900">
                {groqOk ? 'API Key Set' : 'Key Missing'}
              </div>
              <div className="mt-0.5 text-[11px] text-slate-500 truncate">
                {sys?.groq?.model || 'Not configured'}
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-xs font-semibold text-slate-500">Vector Database</span>
                <span
                  className={`h-2.5 w-2.5 rounded-full ${dbOk ? 'bg-emerald-500' : 'bg-slate-400'}`}
                />
              </div>
              <div className="text-sm font-bold text-navy-900">
                {dbOk ? 'FAISS Ready' : 'Not Initialized'}
              </div>
              <div className="mt-0.5 text-[11px] text-slate-500">
                {sys?.vector_db?.chunks ?? 0} embedded chunks
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-xs font-semibold text-slate-500">Document Index</span>
                <span
                  className={`h-2.5 w-2.5 rounded-full ${
                    idxOk ? 'bg-emerald-500' : 'bg-amber-500'
                  }`}
                />
              </div>
              <div className="text-sm font-bold text-navy-900">
                {idxOk ? 'Indexed' : 'Idle'}
              </div>
              <div className="mt-0.5 text-[11px] text-slate-500">
                {sys?.indexing?.documents ?? 0} registered files
              </div>
            </div>
          </div>
          {!groqOk && (
            <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-800 flex items-center justify-between gap-3">
              <span>
                Configure <strong>GROQ_API_KEY</strong> on the backend or in Settings to run live AI checks.
              </span>
              <Link to="/settings" className="font-semibold underline whitespace-nowrap">
                Open Settings
              </Link>
            </div>
          )}
        </div>

        <div className="pg-card p-5 flex flex-col justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-navy-900 font-bold text-sm mb-1.5">
              <Database className="h-4 w-4 text-brand-600" />
              Sample Hackathon Dataset
            </div>
            <p className="text-xs text-slate-500 leading-relaxed">
              Load 10 pre-built documents covering 3 companies, superseded &amp; draft policies, an
              official correction, 10 student records, and conflict scenarios.
            </p>
          </div>
          <button
            onClick={handleLoadSamples}
            disabled={loadingSamples}
            className="pg-btn-primary w-full"
          >
            {loadingSamples ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Sparkles className="h-4 w-4" />
            )}
            {stats?.total_documents ? 'Verify / Load Samples' : 'Load Sample Dataset'}
          </button>
        </div>
      </div>

      {/* Recent Eligibility Checks */}
      <div className="pg-card overflow-hidden">
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100">
          <div>
            <h2 className="text-base font-bold text-navy-900">Recent Eligibility Checks</h2>
            <p className="text-xs text-slate-500">Latest verification decisions recorded by the backend</p>
          </div>
          <Link
            to="/history"
            className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-700"
          >
            View All <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        {loading && !stats ? (
          <div className="flex items-center justify-center py-12 text-slate-400">
            <Loader2 className="h-6 w-6 animate-spin mr-2" /> Loading metrics...
          </div>
        ) : !stats?.recent_checks?.length ? (
          <div className="px-6 py-12 text-center">
            <ShieldCheck className="h-10 w-10 mx-auto text-slate-300 mb-3" />
            <p className="text-sm font-semibold text-navy-900">No eligibility checks yet</p>
            <p className="text-xs text-slate-500 mt-1 mb-4">
              Run your first verification to see decisions and evidence here.
            </p>
            <button onClick={() => navigate('/eligibility')} className="pg-btn-primary text-xs">
              Verify a Student
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500 border-b border-slate-100">
                <tr>
                  <th className="px-6 py-3">Student ID</th>
                  <th className="px-6 py-3">Company</th>
                  <th className="px-6 py-3">Decision</th>
                  <th className="px-6 py-3">Evidence</th>
                  <th className="px-6 py-3">Date</th>
                  <th className="px-6 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {stats.recent_checks.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50/80 transition">
                    <td className="px-6 py-3.5 font-semibold text-navy-900">{item.student_id}</td>
                    <td className="px-6 py-3.5 text-slate-700">{item.company_name}</td>
                    <td className="px-6 py-3.5">
                      <DecisionBadge decision={item.decision} />
                    </td>
                    <td className="px-6 py-3.5">
                      <div className="flex flex-wrap gap-1">
                        {item.evidence?.map((id) => (
                          <span
                            key={id}
                            className="rounded-md bg-slate-100 px-1.5 py-0.5 text-[11px] font-semibold text-slate-700"
                          >
                            {id}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="px-6 py-3.5 text-xs text-slate-500 whitespace-nowrap">
                      {item.timestamp}
                    </td>
                    <td className="px-6 py-3.5 text-right">
                      <Link
                        to={`/history?selected=${encodeURIComponent(item.id)}`}
                        className="text-xs font-semibold text-brand-600 hover:text-brand-700"
                      >
                        View details
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
