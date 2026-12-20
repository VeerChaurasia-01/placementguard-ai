import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Eye, History, Loader2, Search, Trash2 } from 'lucide-react';
import { CriterionStatusBadge, DecisionBadge } from '../components/Badges';
import { EvidenceViewer } from '../components/EvidenceViewer';
import { DocumentPreviewModal } from '../components/DocumentPreviewModal';
import { Modal } from '../components/Modal';
import { useToast } from '../components/Toast';
import {
  clearEligibilityHistory,
  extractError,
  getEligibilityHistory,
  getHistoryDetail,
} from '../services/api';

export const HistoryPage = () => {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [decisionFilter, setDecisionFilter] = useState('all');

  const [selectedDetail, setSelectedDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [previewDocId, setPreviewDocId] = useState(null);
  const [confirmClear, setConfirmClear] = useState(false);
  const [searchParams, setSearchParams] = useSearchParams();
  const toast = useToast();

  const fetchHistory = async () => {
    setLoading(true);
    try {
      const data = await getEligibilityHistory({
        decision: decisionFilter !== 'all' ? decisionFilter : undefined,
      });
      setItems(data.history || []);
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [decisionFilter]);

  useEffect(() => {
    const preselected = searchParams.get('selected');
    if (preselected) {
      openDetail(preselected);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams]);

  const openDetail = async (id) => {
    setDetailLoading(true);
    try {
      const data = await getHistoryDetail(id);
      setSelectedDetail(data);
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setDetailLoading(false);
    }
  };

  const closeDetail = () => {
    setSelectedDetail(null);
    if (searchParams.has('selected')) {
      searchParams.delete('selected');
      setSearchParams(searchParams, { replace: true });
    }
  };

  const handleClear = async () => {
    try {
      await clearEligibilityHistory();
      toast.success('Eligibility history cleared.');
      setConfirmClear(false);
      await fetchHistory();
    } catch (err) {
      toast.error(extractError(err));
    }
  };

  const filtered = items.filter((item) => {
    if (!search.trim()) return true;
    const q = search.trim().toLowerCase();
    return (
      item.student_id.toLowerCase().includes(q) ||
      item.company_name.toLowerCase().includes(q) ||
      (item.reason || '').toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 tracking-tight">Eligibility History</h1>
          <p className="text-sm text-slate-500 mt-1">
            Audit trail of past placement eligibility checks and cited document evidence.
          </p>
        </div>
        {items.length > 0 && (
          <button
            onClick={() => setConfirmClear(true)}
            className="pg-btn-secondary text-xs text-red-600 hover:bg-red-50 hover:border-red-200"
          >
            <Trash2 className="h-3.5 w-3.5" />
            Clear History
          </button>
        )}
      </div>

      <div className="pg-card overflow-hidden">
        <div className="p-4 border-b border-slate-100 flex flex-col sm:flex-row gap-3 items-stretch sm:items-center justify-between">
          <div className="relative flex-1 max-w-sm">
            <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search student ID, company, reason..."
              className="pg-input pl-10 py-2"
            />
          </div>
          <select
            value={decisionFilter}
            onChange={(e) => setDecisionFilter(e.target.value)}
            className="pg-input py-2 w-auto"
          >
            <option value="all">All Decisions</option>
            <option value="eligible">Eligible</option>
            <option value="ineligible">Ineligible</option>
            <option value="insufficient_info">Insufficient Info</option>
          </select>
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-12 text-slate-400">
            <Loader2 className="h-6 w-6 animate-spin mr-2" /> Loading history...
          </div>
        ) : !filtered.length ? (
          <div className="py-12 px-6 text-center">
            <History className="h-9 w-9 mx-auto text-slate-300 mb-2.5" />
            <p className="text-sm font-semibold text-navy-900">No eligibility records found</p>
            <p className="text-xs text-slate-500 mt-1">
              Completed checks will automatically appear here.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500 border-b border-slate-100">
                <tr>
                  <th className="px-5 py-3">Student ID</th>
                  <th className="px-5 py-3">Company</th>
                  <th className="px-5 py-3">Decision</th>
                  <th className="px-5 py-3">Evidence Docs</th>
                  <th className="px-5 py-3">Date</th>
                  <th className="px-5 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filtered.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50/80 transition">
                    <td className="px-5 py-3.5 font-bold text-navy-900">{item.student_id}</td>
                    <td className="px-5 py-3.5 text-slate-700">{item.company_name}</td>
                    <td className="px-5 py-3.5">
                      <DecisionBadge decision={item.decision} />
                    </td>
                    <td className="px-5 py-3.5 text-xs font-medium text-slate-600">
                      <span className="rounded-full bg-brand-50 border border-brand-200 px-2.5 py-0.5 text-brand-700 font-semibold">
                        {item.evidence_count} {item.evidence_count === 1 ? 'doc' : 'docs'}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 text-xs text-slate-500 whitespace-nowrap">
                      {item.timestamp}
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <button
                        onClick={() => openDetail(item.id)}
                        className="pg-btn-secondary text-xs px-3 py-1.5"
                      >
                        <Eye className="h-3.5 w-3.5" />
                        Details
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* History Detail Modal */}
      <Modal
        open={Boolean(selectedDetail) || detailLoading}
        onClose={closeDetail}
        title={
          selectedDetail
            ? `${selectedDetail.result?.student_id} — ${selectedDetail.result?.company_name}`
            : 'Loading check details...'
        }
        subtitle={selectedDetail ? `Recorded on ${selectedDetail.timestamp}` : ''}
        size="xl"
      >
        {detailLoading && !selectedDetail ? (
          <div className="flex items-center justify-center py-12 text-slate-400">
            <Loader2 className="h-6 w-6 animate-spin mr-2" /> Loading...
          </div>
        ) : (
          selectedDetail && (
            <div className="space-y-6">
              <div className="flex flex-wrap items-center gap-3">
                <DecisionBadge decision={selectedDetail.result?.decision} size="lg" />
              </div>
              <p className="text-sm text-slate-700 leading-relaxed bg-slate-50 rounded-xl border border-slate-200 p-4">
                {selectedDetail.result?.reason}
              </p>

              {selectedDetail.result?.criteria_analysis?.length > 0 && (
                <div>
                  <h4 className="text-sm font-bold text-navy-900 mb-2.5">Criteria Breakdown</h4>
                  <div className="overflow-x-auto rounded-xl border border-slate-200">
                    <table className="w-full text-sm text-left">
                      <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500 border-b border-slate-200">
                        <tr>
                          <th className="px-4 py-2.5">Criterion</th>
                          <th className="px-4 py-2.5">Required</th>
                          <th className="px-4 py-2.5">Actual</th>
                          <th className="px-4 py-2.5">Status</th>
                          <th className="px-4 py-2.5">Source</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {selectedDetail.result.criteria_analysis.map((c, idx) => (
                          <tr key={idx}>
                            <td className="px-4 py-2.5 font-medium text-navy-900">{c.criterion}</td>
                            <td className="px-4 py-2.5 text-slate-600">{c.required}</td>
                            <td className="px-4 py-2.5 text-slate-600">{c.actual}</td>
                            <td className="px-4 py-2.5">
                              <CriterionStatusBadge status={c.status} />
                            </td>
                            <td className="px-4 py-2.5 text-xs font-bold text-brand-700">
                              {c.source_document_id}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              <EvidenceViewer
                evidenceDetails={selectedDetail.evidence_details || []}
                onInspectDocument={(id) => setPreviewDocId(id)}
              />
            </div>
          )
        )}
      </Modal>

      <Modal
        open={confirmClear}
        onClose={() => setConfirmClear(false)}
        title="Clear Eligibility History?"
        size="sm"
      >
        <p className="text-sm text-slate-600 mb-5">
          All saved verification records will be permanently deleted from history.
        </p>
        <div className="flex justify-end gap-2.5">
          <button onClick={() => setConfirmClear(false)} className="pg-btn-secondary">
            Cancel
          </button>
          <button onClick={handleClear} className="pg-btn-danger">
            Clear All
          </button>
        </div>
      </Modal>

      <DocumentPreviewModal docId={previewDocId} onClose={() => setPreviewDocId(null)} />
    </div>
  );
};
