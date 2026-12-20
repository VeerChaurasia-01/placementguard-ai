import React, { useEffect, useState } from 'react';
import { Calendar, FileText, Loader2, Tag, UserCheck } from 'lucide-react';
import { Modal } from './Modal';
import { DocStatusBadge } from './Badges';
import { extractError, getDocumentDetail } from '../services/api';

export const DocumentPreviewModal = ({ docId, onClose }) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [detail, setDetail] = useState(null);

  useEffect(() => {
    if (!docId) {
      setDetail(null);
      setError('');
      return;
    }
    let active = true;
    setLoading(true);
    setError('');
    getDocumentDetail(docId)
      .then((data) => {
        if (active) setDetail(data);
      })
      .catch((err) => {
        if (active) setError(extractError(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [docId]);

  const doc = detail?.document;

  return (
    <Modal
      open={Boolean(docId)}
      onClose={onClose}
      title={doc ? `${doc.document_id} — ${doc.document_name}` : `Document ${docId || ''}`}
      subtitle={doc ? `${doc.document_type} • Version ${doc.version}` : 'Loading original source document...'}
      size="lg"
    >
      {loading && (
        <div className="flex flex-col items-center justify-center py-14 text-slate-500">
          <Loader2 className="h-7 w-7 animate-spin text-brand-600 mb-3" />
          <p className="text-sm font-medium">Loading document source...</p>
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {!loading && !error && doc && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <DocStatusBadge status={doc.document_status} />
            <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
              <Tag className="h-3 w-3" /> {doc.document_type}
            </span>
            {doc.company_name && (
              <span className="inline-flex items-center gap-1 rounded-full bg-brand-50 px-2.5 py-0.5 text-xs font-medium text-brand-700">
                <UserCheck className="h-3 w-3" /> {doc.company_name}
              </span>
            )}
            {doc.document_date && (
              <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600">
                <Calendar className="h-3 w-3" /> {doc.document_date}
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 rounded-xl bg-slate-50 border border-slate-200/70 p-3.5 text-xs">
            <div>
              <span className="text-slate-500 block">Source</span>
              <span className="font-semibold text-navy-900">{doc.source || '—'}</span>
            </div>
            <div>
              <span className="text-slate-500 block">Chunks Indexed</span>
              <span className="font-semibold text-navy-900">{doc.chunk_count}</span>
            </div>
            <div>
              <span className="text-slate-500 block">Links</span>
              <span className="font-semibold text-navy-900">
                {doc.supersedes_doc_id
                  ? `Supersedes ${doc.supersedes_doc_id}`
                  : doc.references_doc_id
                  ? `References ${doc.references_doc_id}`
                  : 'Standalone'}
              </span>
            </div>
          </div>

          <div>
            <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <FileText className="h-3.5 w-3.5" /> Original Document Content
            </div>
            <pre className="whitespace-pre-wrap break-words rounded-xl border border-slate-200 bg-navy-950 p-4 text-xs leading-relaxed text-slate-100 font-mono max-h-[420px] overflow-y-auto">
              {detail?.content || '[No readable content.]'}
            </pre>
          </div>
        </div>
      )}
    </Modal>
  );
};
