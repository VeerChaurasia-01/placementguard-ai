import React from 'react';
import { Eye, FileText, Shield } from 'lucide-react';
import { DocStatusBadge } from './Badges';

export const EvidenceViewer = ({ evidenceDetails = [], onInspectDocument }) => {
  if (!evidenceDetails.length) {
    return (
      <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
        No supporting evidence documents were returned.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Shield className="h-4 w-4 text-brand-600" />
          <h4 className="text-sm font-bold text-navy-900">
            Minimal Supporting Evidence ({evidenceDetails.length}/5 max unique IDs)
          </h4>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {evidenceDetails.map((ev) => (
            <span
              key={ev.document_id}
              className="rounded-full border border-brand-200 bg-brand-50 px-2.5 py-0.5 text-xs font-bold text-brand-700"
            >
              {ev.document_id}
            </span>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-3">
        {evidenceDetails.map((ev) => (
          <div
            key={ev.document_id}
            className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 flex flex-col sm:flex-row sm:items-start justify-between gap-4 hover:border-brand-200 hover:bg-white transition"
          >
            <div className="space-y-2 min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-2.5 py-0.5 text-xs font-bold text-white">
                  <FileText className="h-3 w-3" />
                  {ev.document_id}
                </span>
                <DocStatusBadge status={ev.document_status} />
                <span className="text-xs font-medium text-slate-500">{ev.document_type}</span>
              </div>

              <div className="text-sm font-semibold text-navy-900">{ev.document_name}</div>

              {ev.explanation && (
                <p className="text-xs text-slate-600 leading-relaxed">
                  <span className="font-semibold text-slate-700">Why it supports the decision: </span>
                  {ev.explanation}
                </p>
              )}

              <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-slate-500">
                {ev.company_name && <span>Company: {ev.company_name}</span>}
                {ev.version && <span>Version: {ev.version}</span>}
                {ev.document_date && <span>Date: {ev.document_date}</span>}
                {ev.source && <span>Source: {ev.source}</span>}
              </div>
            </div>

            <button
              onClick={() => onInspectDocument?.(ev.document_id)}
              className="pg-btn-secondary shrink-0 text-xs px-3 py-2"
            >
              <Eye className="h-3.5 w-3.5" />
              Inspect Source
            </button>
          </div>
        ))}
      </div>
    </div>
  );
};
