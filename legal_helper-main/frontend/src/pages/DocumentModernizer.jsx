import { useCallback, useEffect, useState } from "react";
import { useDropzone } from "react-dropzone";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  UploadCloud,
  FileText,
  Sparkles,
  Trash2,
  Loader2,
  FileCheck2,
  ArrowRight,
} from "lucide-react";
import { documentService } from "../services/documentService";
import { errorMessage } from "../services/api";
import { useToast } from "../context/ToastContext.jsx";
import { formatDateTime } from "../utils/format";
import Card from "../components/ui/Card.jsx";
import Button from "../components/ui/Button.jsx";
import EmptyState from "../components/ui/EmptyState.jsx";

const ACCEPT = {
  "application/pdf": [".pdf"],
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
  "text/plain": [".txt"],
  "image/png": [".png"],
  "image/jpeg": [".jpg", ".jpeg"],
};
const MAX_BYTES = 10 * 1024 * 1024;

function DocPane({ title, text, tone }) {
  return (
    <div className="flex flex-col rounded-2xl border border-slate-200 bg-white">
      <div className={`flex items-center gap-2 border-b border-slate-100 px-4 py-2.5 text-sm font-semibold ${tone}`}>
        {title}
      </div>
      <div className="scroll-slim max-h-[28rem] overflow-y-auto whitespace-pre-wrap p-4 text-sm leading-relaxed text-slate-700">
        {text || <span className="text-slate-400">No text available.</span>}
      </div>
    </div>
  );
}

export default function DocumentModernizer() {
  const toast = useToast();
  const qc = useQueryClient();
  const [active, setActive] = useState(null); // active document object
  const [progress, setProgress] = useState(0);

  const { data: documents = [] } = useQuery({
    queryKey: ["documents"],
    queryFn: documentService.list,
  });

  const uploadMut = useMutation({
    mutationFn: (file) => documentService.upload(file, setProgress),
    onSuccess: (doc) => {
      setProgress(0);
      setActive(doc);
      qc.invalidateQueries({ queryKey: ["documents"] });
      toast.success("Document uploaded and text extracted.");
    },
    onError: (e) => {
      setProgress(0);
      toast.error(errorMessage(e, "Upload failed."));
    },
  });

  const simplifyMut = useMutation({
    mutationFn: (id) => documentService.simplify(id),
    onSuccess: (doc) => {
      setActive(doc);
      qc.invalidateQueries({ queryKey: ["documents"] });
      if (doc.status === "PROCESSING") toast.success("Started. Sections will appear as they finish.");
      else toast.success("Simplified version ready.");
    },
    onError: (e) => toast.error(errorMessage(e, "Could not simplify the document.")),
  });

  const deleteMut = useMutation({
    mutationFn: (id) => documentService.remove(id),
    onSuccess: (_data, id) => {
      if (active?.id === id) setActive(null);
      qc.invalidateQueries({ queryKey: ["documents"] });
      toast.success("Document deleted.");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  const onDrop = useCallback(
    (accepted, rejected) => {
      if (rejected?.length) {
        toast.error("Unsupported file or file too large (max 10 MB).");
        return;
      }
      if (accepted?.[0]) uploadMut.mutate(accepted[0]);
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [toast]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPT,
    maxSize: MAX_BYTES,
    multiple: false,
  });

  const uploading = uploadMut.isPending;
  const processing = active?.status === "PROCESSING";

  // Long documents are rewritten in the background: poll until it finishes.
  useEffect(() => {
    if (!active || active.status !== "PROCESSING") return undefined;
    const id = active.id;
    const timer = setInterval(async () => {
      try {
        const fresh = await documentService.get(id);
        setActive((cur) => (cur && cur.id === id ? fresh : cur));
        if (fresh.status !== "PROCESSING") {
          qc.invalidateQueries({ queryKey: ["documents"] });
          toast.success("Simplified version ready.");
        }
      } catch {
        /* keep polling; a transient error should not stop the job view */
      }
    }, 3000);
    return () => clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active?.id, active?.status]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-serif text-3xl font-semibold text-ink-900">Document modernizer</h1>
        <p className="mt-1 text-slate-500">
          Upload a dense legal document and read a plain-language version, side by side.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Upload + list */}
        <div className="space-y-4 lg:col-span-1">
          <div
            {...getRootProps()}
            className={`cursor-pointer rounded-2xl border-2 border-dashed p-6 text-center transition-colors ${
              isDragActive ? "border-brand-500 bg-brand-50" : "border-slate-300 bg-white hover:border-brand-400"
            }`}
          >
            <input {...getInputProps()} />
            <span className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-brand-50 text-brand-600">
              {uploading ? <Loader2 className="animate-spin" size={22} /> : <UploadCloud size={22} />}
            </span>
            {uploading ? (
              <>
                <p className="text-sm font-medium text-ink-900">Uploading… {progress}%</p>
                <div className="mx-auto mt-2 h-1.5 w-40 overflow-hidden rounded-full bg-slate-200">
                  <div className="h-full bg-brand-600 transition-all" style={{ width: `${progress}%` }} />
                </div>
              </>
            ) : (
              <>
                <p className="text-sm font-medium text-ink-900">
                  {isDragActive ? "Drop the file here" : "Drag & drop or click to upload"}
                </p>
                <p className="mt-1 text-xs text-slate-400">PDF, DOCX, TXT, PNG, JPG · up to 10 MB</p>
              </>
            )}
          </div>

          <div>
            <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
              Your documents
            </p>
            {documents.length === 0 ? (
              <p className="rounded-xl border border-slate-200 bg-white p-4 text-center text-sm text-slate-400">
                Nothing uploaded yet.
              </p>
            ) : (
              <div className="space-y-2">
                {documents.map((d) => (
                  <div
                    key={d.id}
                    className={`flex items-center gap-2 rounded-xl border p-3 transition-colors ${
                      active?.id === d.id ? "border-brand-300 bg-brand-50" : "border-slate-200 bg-white hover:bg-slate-50"
                    }`}
                  >
                    <button
                      onClick={() => setActive(d)}
                      className="flex min-w-0 flex-1 items-center gap-2 text-left"
                    >
                      <FileText size={16} className="shrink-0 text-slate-400" />
                      <span className="min-w-0">
                        <span className="block truncate text-sm font-medium text-ink-900">
                          {d.original_filename}
                        </span>
                        <span className="block text-xs text-slate-400">{formatDateTime(d.created_at)}</span>
                      </span>
                    </button>
                    {d.status === "SIMPLIFIED" && (
                      <FileCheck2 size={15} className="shrink-0 text-emerald-500" title="Simplified" />
                    )}
                    <button
                      onClick={() => deleteMut.mutate(d.id)}
                      className="shrink-0 rounded-lg p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      title="Delete"
                    >
                      <Trash2 size={15} />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Comparison */}
        <div className="lg:col-span-2">
          {!active ? (
            <EmptyState
              icon={FileText}
              title="No document selected"
              description="Upload a document or pick one from the list to see the original and simplified versions side by side."
            />
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="min-w-0">
                  <p className="truncate font-serif text-lg font-semibold text-ink-900">
                    {active.original_filename}
                  </p>
                  <p className="text-xs text-slate-400">Status: {active.status}</p>
                </div>
                <Button
                  onClick={() => simplifyMut.mutate(active.id)}
                  loading={simplifyMut.isPending || processing}
                  variant={active.simplified_text ? "outline" : "primary"}
                >
                  <Sparkles size={16} />
                  {processing ? "Working..." : active.simplified_text ? "Re-simplify" : "Simplify document"}
                </Button>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                <DocPane title="Original" text={active.document_text} tone="text-ink-700" />
                {active.simplified_text ? (
                  <DocPane title="Plain-language version" text={active.simplified_text} tone="text-brand-700" />
                ) : (
                  <div className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-white p-6 text-center">
                    <Sparkles className="mb-2 text-brand-500" size={22} />
                    <p className="text-sm text-slate-500">
                      Click <span className="font-medium text-ink-800">Simplify document</span> to
                      generate a plain-language version.
                    </p>
                    <ArrowRight className="mt-3 rotate-180 text-slate-300 md:rotate-180" size={18} />
                  </div>
                )}
              </div>

              <p className="rounded-xl border border-brass-300/60 bg-brass-50 px-4 py-3 text-xs text-ink-700">
                Simplification rephrases common legal wording for readability. It does not change the
                legal meaning of the document and is not a substitute for professional review.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
