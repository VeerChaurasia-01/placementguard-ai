import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  AlertTriangle,
  Building2,
  CheckCircle2,
  Code2,
  GraduationCap,
  Loader2,
  ShieldCheck,
  XCircle,
} from 'lucide-react';
import { CriterionStatusBadge, DecisionBadge } from '../components/Badges';
import { EvidenceViewer } from '../components/EvidenceViewer';
import { DocumentPreviewModal } from '../components/DocumentPreviewModal';
import { useToast } from '../components/Toast';
import { checkEligibility, extractError, getDocuments } from '../services/api';

export const EligibilityPage = () => {
  const [studentId, setStudentId] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [branchHint, setBranchHint] = useState('');
  const [gradYearHint, setGradYearHint] = useState('');
  const [companies, setCompanies] = useState([]);
  const [students, setStudents] = useState([]);

  const [submitting, setSubmitting] = useState(false);
  const [response, setResponse] = useState(null);
  const [activeTab, setActiveTab] = useState('criteria');
  const [previewDocId, setPreviewDocId] = useState(null);
  const toast = useToast();

  useEffect(() => {
    getDocuments()
      .then((data) => {
        setCompanies(data.companies || []);
        setStudents(data.students || []);
      })
      .catch(() => {});
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!studentId.trim() || !companyName.trim()) {
      toast.warning('Please enter both Student ID and Company Name.');
      return;
    }
    setSubmitting(true);
    setResponse(null);
    try {
      const data = await checkEligibility({
        student_id: studentId.trim().toUpperCase(),
        company_name: companyName.trim(),
        branch_hint: branchHint.trim(),
        grad_year_hint: gradYearHint.trim(),
      });
      setResponse(data);
      setActiveTab('evidence');
      const dec = data?.result?.decision;
      if (dec === 'eligible') toast.success('Verification complete: Student is ELIGIBLE.');
      else if (dec === 'ineligible') toast.info('Verification complete: Student is INELIGIBLE.');
      else toast.warning('Verification complete: Insufficient information.');
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setSubmitting(false);
    }
  };

  const result = response?.result;
  const policyRes = response?.policy_resolution;

  const bannerStyles = {
    eligible: {
      wrap: 'bg-emerald-50 border-emerald-200 border-l-emerald-500 text-emerald-900',
      Icon: CheckCircle2,
      title: 'ELIGIBLE',
      iconCls: 'text-emerald-600',
    },
    ineligible: {
      wrap: 'bg-red-50 border-red-200 border-l-red-500 text-red-900',
      Icon: XCircle,
      title: 'INELIGIBLE',
      iconCls: 'text-red-600',
    },
    insufficient_info: {
      wrap: 'bg-amber-50 border-amber-200 border-l-amber-500 text-amber-900',
      Icon: AlertTriangle,
      title: 'INSUFFICIENT INFORMATION',
      iconCls: 'text-amber-600',
    },
  };
  const banner = result ? bannerStyles[result.decision] || bannerStyles.insufficient_info : null;
  const BannerIcon = banner?.Icon;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900 tracking-tight">Eligibility Verification</h1>
        <p className="text-sm text-slate-500 mt-1">
          Retrieves authoritative policies, resolves conflicts, evaluates criteria, and selects minimal evidence.
        </p>
      </div>

      {/* Form Card */}
      <form onSubmit={handleSubmit} className="pg-card p-6 space-y-5">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
              Student ID <span className="text-red-500">*</span>
            </label>
            <div className="relative">
              <GraduationCap className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={studentId}
                onChange={(e) => setStudentId(e.target.value)}
                placeholder="e.g., STU101"
                list="student-suggestions"
                className="pg-input pl-10"
                required
              />
              <datalist id="student-suggestions">
                {students.map((s) => (
                  <option key={s} value={s} />
                ))}
              </datalist>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
              Company Name <span className="text-red-500">*</span>
            </label>
            <div className="relative">
              <Building2 className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                placeholder="e.g., ABC Technologies"
                list="company-suggestions"
                className="pg-input pl-10"
                required
              />
              <datalist id="company-suggestions">
                {companies.map((c) => (
                  <option key={c} value={c} />
                ))}
              </datalist>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
              Branch <span className="text-slate-400 font-normal">(optional)</span>
            </label>
            <input
              type="text"
              value={branchHint}
              onChange={(e) => setBranchHint(e.target.value)}
              placeholder="e.g., CSE, IT, ECE"
              className="pg-input"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
              Graduation Year <span className="text-slate-400 font-normal">(optional)</span>
            </label>
            <input
              type="text"
              value={gradYearHint}
              onChange={(e) => setGradYearHint(e.target.value)}
              placeholder="e.g., 2027"
              className="pg-input"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <div className="text-xs text-slate-500">
            {companies.length > 0 && (
              <span>
                Indexed companies: <strong className="text-navy-900">{companies.join(', ')}</strong>
              </span>
            )}
          </div>
          <button type="submit" disabled={submitting} className="pg-btn-primary px-6 py-2.5">
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Verifying Eligibility...
              </>
            ) : (
              <>
                <ShieldCheck className="h-4 w-4" />
                Verify Eligibility
              </>
            )}
          </button>
        </div>
      </form>

      {/* Active Loading State */}
      {submitting && (
        <div className="pg-card p-8 text-center space-y-3">
          <Loader2 className="h-8 w-8 animate-spin text-brand-600 mx-auto" />
          <div className="text-sm font-bold text-navy-900">Running PlacementGuard AI Pipeline</div>
          <p className="text-xs text-slate-500 max-w-md mx-auto">
            Searching FAISS index, filtering by metadata, resolving policy authority &amp; corrections,
            evaluating criteria with Groq, and auditing minimal evidence...
          </p>
        </div>
      )}

      {/* Results */}
      {!submitting && result && banner && (
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-5"
        >
          {/* Decision Banner */}
          <div className={`rounded-2xl border border-l-[6px] p-6 shadow-card ${banner.wrap}`}>
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="flex items-start gap-3.5">
                <BannerIcon className={`h-7 w-7 mt-0.5 shrink-0 ${banner.iconCls}`} />
                <div>
                  <div className="flex flex-wrap items-center gap-2.5">
                    <span className="text-xl font-extrabold tracking-tight">{banner.title}</span>
                    <DecisionBadge decision={result.decision} />
                  </div>
                  <p className="mt-1 text-sm font-semibold opacity-90">
                    {result.student_id} &bull; {result.company_name}
                  </p>
                  <p className="mt-2.5 text-sm leading-relaxed max-w-3xl">{result.reason}</p>
                </div>
              </div>
              <div className="text-xs font-medium opacity-75 whitespace-nowrap">
                {response.timestamp}
              </div>
            </div>
          </div>

          {/* Policy Authority Strip */}
          {policyRes && (
            <div className="pg-card p-4 flex flex-wrap items-center gap-3 text-xs">
              <span className="font-bold uppercase tracking-wider text-slate-500">
                Authority Resolution:
              </span>
              {policyRes.authoritative_doc_ids?.length > 0 && (
                <span className="rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-1 font-semibold text-emerald-700">
                  Authoritative: {policyRes.authoritative_doc_ids.join(', ')}
                </span>
              )}
              {policyRes.ignored_superseded_ids?.length > 0 && (
                <span className="rounded-full bg-slate-100 border border-slate-200 px-2.5 py-1 font-medium text-slate-600">
                  Ignored Superseded: {policyRes.ignored_superseded_ids.join(', ')}
                </span>
              )}
              {policyRes.ignored_draft_ids?.length > 0 && (
                <span className="rounded-full bg-amber-50 border border-amber-200 px-2.5 py-1 font-medium text-amber-800">
                  Ignored Draft: {policyRes.ignored_draft_ids.join(', ')}
                </span>
              )}
              {policyRes.has_student_record_conflict && (
                <span className="rounded-full bg-red-50 border border-red-200 px-2.5 py-1 font-semibold text-red-700">
                  Contradictory Student Records Flagged
                </span>
              )}
            </div>
          )}

          {/* Tabbed Details */}
          <div className="pg-card overflow-hidden">
            <div className="flex border-b border-slate-200 px-2 pt-2 gap-1 bg-slate-50/70">
              {[
                { id: 'evidence', label: `Evidence Viewer (${response.evidence_details?.length || 0})` },
                { id: 'criteria', label: `Criteria Analysis (${result.criteria_analysis?.length || 0})` },
                { id: 'json', label: 'Raw JSON', icon: Code2 },
              ].map((t) => (
                <button
                  key={t.id}
                  onClick={() => setActiveTab(t.id)}
                  className={`px-4 py-2.5 text-xs sm:text-sm font-semibold rounded-t-xl border-b-2 transition inline-flex items-center gap-1.5 ${
                    activeTab === t.id
                      ? 'border-brand-600 bg-white text-brand-700'
                      : 'border-transparent text-slate-500 hover:text-navy-900'
                  }`}
                >
                  {t.icon && <t.icon className="h-3.5 w-3.5" />}
                  {t.label}
                </button>
              ))}
            </div>

            <div className="p-5 sm:p-6">
              {activeTab === 'evidence' && (
                <EvidenceViewer
                  evidenceDetails={response.evidence_details || []}
                  onInspectDocument={(id) => setPreviewDocId(id)}
                />
              )}

              {activeTab === 'criteria' && (
                result.criteria_analysis?.length ? (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm text-left">
                      <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500 border-b border-slate-200">
                        <tr>
                          <th className="px-4 py-3">Criterion</th>
                          <th className="px-4 py-3">Required</th>
                          <th className="px-4 py-3">Actual</th>
                          <th className="px-4 py-3">Status</th>
                          <th className="px-4 py-3">Source Doc</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {result.criteria_analysis.map((c, idx) => (
                          <tr key={idx} className="hover:bg-slate-50/70">
                            <td className="px-4 py-3 font-semibold text-navy-900">{c.criterion}</td>
                            <td className="px-4 py-3 text-slate-700">{c.required}</td>
                            <td className="px-4 py-3 text-slate-700">{c.actual}</td>
                            <td className="px-4 py-3">
                              <CriterionStatusBadge status={c.status} />
                            </td>
                            <td className="px-4 py-3">
                              {c.source_document_id ? (
                                <button
                                  onClick={() => setPreviewDocId(c.source_document_id)}
                                  className="rounded-md bg-brand-50 border border-brand-200 px-2 py-0.5 text-xs font-bold text-brand-700 hover:bg-brand-100 transition"
                                >
                                  {c.source_document_id}
                                </button>
                              ) : (
                                '—'
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="text-sm text-slate-500">No individual criteria breakdown returned.</p>
                )
              )}

              {activeTab === 'json' && (
                <pre className="rounded-xl bg-navy-950 p-4 text-xs text-slate-100 font-mono overflow-x-auto leading-relaxed">
                  {JSON.stringify(result, null, 2)}
                </pre>
              )}
            </div>
          </div>
        </motion.div>
      )}

      <DocumentPreviewModal docId={previewDocId} onClose={() => setPreviewDocId(null)} />
    </div>
  );
};
