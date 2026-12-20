import React, { useEffect, useRef, useState } from 'react';
import {
  Database,
  Eye,
  FileUp,
  Loader2,
  RefreshCw,
  Search,
  Sparkles,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import { DocStatusBadge } from '../components/Badges';
import { DocumentPreviewModal } from '../components/DocumentPreviewModal';
import { Modal } from '../components/Modal';
import { useToast } from '../components/Toast';
import {
  deleteDocument,
  extractError,
  getDocuments,
  loadSampleDataset,
  reindexDocuments,
  uploadDocument,
} from '../services/api';

const DOC_TYPES = [
  'Placement Policy',
  'Policy Correction',
  'Student Record',
  'Email / Note',
  'Other',
];

const DOC_STATUSES = ['Unknown', 'Official', 'Draft', 'Superseded', 'Correction'];

export const DocumentsPage = () => {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [typeFilter, setTypeFilter] = useState('all');

  // Upload state
  const fileInputRef = useRef(null);
  const [dragging, setDragging] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [docName, setDocName] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [docType, setDocType] = useState('Placement Policy');
  const [docStatus, setDocStatus] = useState('Unknown');
  const [version, setVersion] = useState('1.0');
  const [docDate, setDocDate] = useState(new Date().toISOString().slice(0, 10));
  const [source, setSource] = useState('Placement Cell Upload');
  const [refsDoc, setRefsDoc] = useState('');
  const [supsDoc, setSupsDoc] = useState('');
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);

  // Actions state
  const [reindexing, setReindexing] = useState(false);
  const [loadingSamples, setLoadingSamples] = useState(false);
  const [previewDocId, setPreviewDocId] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const toast = useToast();

  const fetchDocs = async () => {
    setLoading(true);
    try {
      const data = await getDocuments({
        search: search.trim() || undefined,
        status: statusFilter !== 'all' ? statusFilter : undefined,
        type: typeFilter !== 'all' ? typeFilter : undefined,
      });
      setDocuments(data.documents || []);
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocs();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter, typeFilter]);

  const handleFilePick = (file) => {
    if (!file) return;
    const ext = file.name.slice(file.name.lastIndexOf('.')).toLowerCase();
    if (!['.pdf', '.txt', '.csv'].includes(ext)) {
      toast.error('Unsupported file type. Only PDF, TXT, and CSV are allowed.');
      return;
    }
    setSelectedFile(file);
    if (!docName) {
      setDocName(file.name.replace(/\.[^.]+$/, ''));
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files?.[0];
    handleFilePick(file);
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      toast.warning('Please select a PDF, TXT, or CSV file first.');
      return;
    }
    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('document_name', docName.trim() || selectedFile.name);
    formData.append('company_name', companyName.trim());
    formData.append('document_type', docType);
    formData.append('document_status', docStatus);
    formData.append('version', version.trim() || '1.0');
    formData.append('document_date', docDate);
    formData.append('source', source.trim() || 'Web Upload');
    if (refsDoc.trim()) formData.append('references_doc_id', refsDoc.trim().toUpperCase());
    if (supsDoc.trim()) formData.append('supersedes_doc_id', supsDoc.trim().toUpperCase());

    setUploading(true);
    setUploadProgress(0);
    try {
      const res = await uploadDocument(formData, (evt) => {
        if (evt.total) {
          setUploadProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      });
      toast.success(res.message || 'Document uploaded and indexed.');
      setSelectedFile(null);
      setDocName('');
      setCompanyName('');
      setDocStatus('Unknown');
      setVersion('1.0');
      setRefsDoc('');
      setSupsDoc('');
      if (fileInputRef.current) fileInputRef.current.value = '';
      await fetchDocs();
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  const handleReindex = async () => {
    setReindexing(true);
    try {
      const res = await reindexDocuments();
      toast.success(res.message || 'FAISS index rebuilt.');
      await fetchDocs();
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setReindexing(false);
    }
  };

  const handleLoadSamples = async () => {
    setLoadingSamples(true);
    try {
      const res = await loadSampleDataset();
      if (res.loaded > 0) toast.success(`Loaded ${res.loaded} sample documents.`);
      else toast.info(res.messages?.join(' ') || 'Sample documents already loaded.');
      await fetchDocs();
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setLoadingSamples(false);
    }
  };

  const confirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      const res = await deleteDocument(deleteTarget.document_id);
      toast.success(res.message || `Deleted ${deleteTarget.document_id}.`);
      setDeleteTarget(null);
      await fetchDocs();
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setDeleting(false);
    }
  };

  const filteredDocs = documents.filter((d) => {
    if (!search.trim()) return true;
    const q = search.trim().toLowerCase();
    return (
      d.document_id.toLowerCase().includes(q) ||
      d.document_name.toLowerCase().includes(q) ||
      (d.company_name || '').toLowerCase().includes(q) ||
      (d.source || '').toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 tracking-tight">Document Management</h1>
          <p className="text-sm text-slate-500 mt-1">
            Upload, inspect, filter, and manage placement policies, corrections, and student records.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={handleLoadSamples}
            disabled={loadingSamples}
            className="pg-btn-secondary text-xs"
          >
            {loadingSamples ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Sparkles className="h-3.5 w-3.5 text-brand-600" />
            )}
            Load Samples
          </button>
          <button onClick={handleReindex} disabled={reindexing} className="pg-btn-secondary text-xs">
            <RefreshCw className={`h-3.5 w-3.5 ${reindexing ? 'animate-spin' : ''}`} />
            Rebuild FAISS Index
          </button>
        </div>
      </div>

      {/* Drag & Drop Upload Form */}
      <form onSubmit={handleUpload} className="pg-card p-6 space-y-5">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          className={`cursor-pointer rounded-2xl border-2 border-dashed p-7 text-center transition ${
            dragging
              ? 'border-brand-500 bg-brand-50/70'
              : selectedFile
              ? 'border-emerald-300 bg-emerald-50/40'
              : 'border-slate-200 bg-slate-50/60 hover:border-brand-300 hover:bg-brand-50/30'
          }`}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.txt,.csv"
            className="hidden"
            onChange={(e) => handleFilePick(e.target.files?.[0])}
          />
          <UploadCloud
            className={`h-9 w-9 mx-auto mb-2.5 ${
              selectedFile ? 'text-emerald-600' : 'text-brand-600'
            }`}
          />
          {selectedFile ? (
            <div>
              <p className="text-sm font-bold text-navy-900">{selectedFile.name}</p>
              <p className="text-xs text-slate-500 mt-0.5">
                {(selectedFile.size / 1024).toFixed(1)} KB &bull; Click to change file
              </p>
            </div>
          ) : (
            <div>
              <p className="text-sm font-semibold text-navy-900">
                Drag and drop a file here, or click to browse
              </p>
              <p className="text-xs text-slate-500 mt-1">
                Supports PDF, TXT, and CSV files (max 10 MB)
              </p>
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Document Name
            </label>
            <input
              type="text"
              value={docName}
              onChange={(e) => setDocName(e.target.value)}
              placeholder="Defaults to filename"
              className="pg-input"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Company Name
            </label>
            <input
              type="text"
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              placeholder="e.g., ABC Technologies"
              className="pg-input"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Document Type
            </label>
            <select
              value={docType}
              onChange={(e) => setDocType(e.target.value)}
              className="pg-input"
            >
              {DOC_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Document Status
            </label>
            <select
              value={docStatus}
              onChange={(e) => setDocStatus(e.target.value)}
              className="pg-input"
            >
              {DOC_STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Version
            </label>
            <input
              type="text"
              value={version}
              onChange={(e) => setVersion(e.target.value)}
              className="pg-input"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Document Date
            </label>
            <input
              type="date"
              value={docDate}
              onChange={(e) => setDocDate(e.target.value)}
              className="pg-input"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Source
            </label>
            <input
              type="text"
              value={source}
              onChange={(e) => setSource(e.target.value)}
              className="pg-input"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">
              References Doc ID
            </label>
            <input
              type="text"
              value={refsDoc}
              onChange={(e) => setRefsDoc(e.target.value)}
              placeholder="Optional (e.g., DOC004)"
              className="pg-input"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Supersedes Doc ID
            </label>
            <input
              type="text"
              value={supsDoc}
              onChange={(e) => setSupsDoc(e.target.value)}
              placeholder="Optional (e.g., DOC002)"
              className="pg-input"
            />
          </div>
        </div>

        {uploading && (
          <div className="space-y-1.5">
            <div className="flex justify-between text-xs font-medium text-slate-600">
              <span>Uploading and indexing into FAISS...</span>
              <span>{uploadProgress}%</span>
            </div>
            <div className="h-2 w-full rounded-full bg-slate-200 overflow-hidden">
              <div
                className="h-full bg-brand-600 transition-all duration-200"
                style={{ width: `${Math.max(uploadProgress, 8)}%` }}
              />
            </div>
          </div>
        )}

        <div className="flex justify-end">
          <button type="submit" disabled={uploading} className="pg-btn-primary">
            {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileUp className="h-4 w-4" />}
            Upload &amp; Index Document
          </button>
        </div>
      </form>

      {/* Filter Bar + Table */}
      <div className="pg-card overflow-hidden">
        <div className="p-4 border-b border-slate-100 flex flex-col sm:flex-row gap-3 items-stretch sm:items-center justify-between">
          <div className="relative flex-1 max-w-sm">
            <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by ID, name, company..."
              className="pg-input pl-10 py-2"
            />
          </div>
          <div className="flex flex-wrap gap-2">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="pg-input py-2 w-auto"
            >
              <option value="all">All Statuses</option>
              {DOC_STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="pg-input py-2 w-auto"
            >
              <option value="all">All Types</option>
              {DOC_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-12 text-slate-400">
            <Loader2 className="h-6 w-6 animate-spin mr-2" /> Loading documents...
          </div>
        ) : !filteredDocs.length ? (
          <div className="py-12 px-6 text-center">
            <Database className="h-9 w-9 mx-auto text-slate-300 mb-2.5" />
            <p className="text-sm font-semibold text-navy-900">No matching documents</p>
            <p className="text-xs text-slate-500 mt-1">
              Upload a document above or load the sample hackathon dataset.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500 border-b border-slate-100">
                <tr>
                  <th className="px-5 py-3">Doc ID</th>
                  <th className="px-5 py-3">Name</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3">Type</th>
                  <th className="px-5 py-3">Company</th>
                  <th className="px-5 py-3">Version</th>
                  <th className="px-5 py-3">Chunks</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredDocs.map((d) => (
                  <tr key={d.document_id} className="hover:bg-slate-50/80 transition">
                    <td className="px-5 py-3.5 font-bold text-navy-900 whitespace-nowrap">
                      {d.document_id}
                    </td>
                    <td className="px-5 py-3.5">
                      <div className="font-semibold text-navy-900">{d.document_name}</div>
                      <div className="text-[11px] text-slate-500">{d.document_date || '—'}</div>
                    </td>
                    <td className="px-5 py-3.5">
                      <DocStatusBadge status={d.document_status} />
                    </td>
                    <td className="px-5 py-3.5 text-slate-600 text-xs whitespace-nowrap">
                      {d.document_type}
                    </td>
                    <td className="px-5 py-3.5 text-slate-700 text-xs">
                      {d.company_name || '—'}
                    </td>
                    <td className="px-5 py-3.5 text-slate-600 text-xs">{d.version}</td>
                    <td className="px-5 py-3.5 text-slate-600 text-xs">{d.chunk_count}</td>
                    <td className="px-5 py-3.5 text-right whitespace-nowrap">
                      <button
                        onClick={() => setPreviewDocId(d.document_id)}
                        className="inline-flex items-center justify-center rounded-lg p-1.5 text-slate-500 hover:bg-brand-50 hover:text-brand-700 transition mr-1"
                        title="Preview document"
                      >
                        <Eye className="h-4 w-4" />
                      </button>
                      <button
                        onClick={() => setDeleteTarget(d)}
                        className="inline-flex items-center justify-center rounded-lg p-1.5 text-slate-500 hover:bg-red-50 hover:text-red-600 transition"
                        title="Delete document"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Modals */}
      <DocumentPreviewModal docId={previewDocId} onClose={() => setPreviewDocId(null)} />

      <Modal
        open={Boolean(deleteTarget)}
        onClose={() => !deleting && setDeleteTarget(null)}
        title="Delete Document?"
        subtitle={
          deleteTarget ? `${deleteTarget.document_id} — ${deleteTarget.document_name}` : ''
        }
        size="sm"
      >
        <p className="text-sm text-slate-600 leading-relaxed mb-5">
          This removes the document from the registry and rebuilds the FAISS vector index. This
          action cannot be undone.
        </p>
        <div className="flex justify-end gap-2.5">
          <button
            onClick={() => setDeleteTarget(null)}
            disabled={deleting}
            className="pg-btn-secondary"
          >
            Cancel
          </button>
          <button onClick={confirmDelete} disabled={deleting} className="pg-btn-danger">
            {deleting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
            Delete &amp; Reindex
          </button>
        </div>
      </Modal>
    </div>
  );
};
