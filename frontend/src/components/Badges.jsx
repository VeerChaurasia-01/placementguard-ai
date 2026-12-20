import React from 'react';
import {
  AlertCircle,
  CheckCircle2,
  FileCheck2,
  FileClock,
  FilePenLine,
  FileWarning,
  HelpCircle,
  XCircle,
} from 'lucide-react';

export const DecisionBadge = ({ decision, size = 'sm' }) => {
  const map = {
    eligible: {
      label: 'Eligible',
      cls: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      Icon: CheckCircle2,
    },
    ineligible: {
      label: 'Ineligible',
      cls: 'bg-red-50 text-red-700 border-red-200',
      Icon: XCircle,
    },
    insufficient_info: {
      label: 'Insufficient Info',
      cls: 'bg-amber-50 text-amber-800 border-amber-200',
      Icon: AlertCircle,
    },
  };
  const cfg = map[decision] || {
    label: decision || 'Unknown',
    cls: 'bg-slate-100 text-slate-700 border-slate-200',
    Icon: HelpCircle,
  };
  const sizeCls = size === 'lg' ? 'px-3.5 py-1.5 text-sm gap-2' : 'px-2.5 py-1 text-xs gap-1.5';
  const Icon = cfg.Icon;
  return (
    <span className={`inline-flex items-center rounded-full border font-semibold ${cfg.cls} ${sizeCls}`}>
      <Icon className={size === 'lg' ? 'h-4 w-4' : 'h-3.5 w-3.5'} />
      {cfg.label}
    </span>
  );
};

export const DocStatusBadge = ({ status }) => {
  const map = {
    Official: {
      cls: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      Icon: FileCheck2,
    },
    Correction: {
      cls: 'bg-blue-50 text-blue-700 border-blue-200',
      Icon: FilePenLine,
    },
    Draft: {
      cls: 'bg-amber-50 text-amber-800 border-amber-200',
      Icon: FileWarning,
    },
    Superseded: {
      cls: 'bg-slate-100 text-slate-600 border-slate-200 line-through decoration-slate-400',
      Icon: FileClock,
    },
    Unknown: {
      cls: 'bg-slate-100 text-slate-600 border-slate-200',
      Icon: HelpCircle,
    },
  };
  const cfg = map[status] || map.Unknown;
  const Icon = cfg.Icon;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cfg.cls}`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" />
      <span>{status || 'Unknown'}</span>
    </span>
  );
};

export const CriterionStatusBadge = ({ status }) => {
  const map = {
    satisfied: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    not_satisfied: 'bg-red-50 text-red-700 border-red-200',
    unknown: 'bg-amber-50 text-amber-800 border-amber-200',
  };
  const labels = {
    satisfied: 'Satisfied',
    not_satisfied: 'Not Satisfied',
    unknown: 'Unknown',
  };
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
        map[status] || map.unknown
      }`}
    >
      {labels[status] || status}
    </span>
  );
};
