import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, Pencil, Trash2, BookOpen } from "lucide-react";
import { adminService } from "../../services/adminService";
import { errorMessage } from "../../services/api";
import { useToast } from "../../context/ToastContext.jsx";
import { DOMAINS } from "../../utils/constants";
import Card from "../../components/ui/Card.jsx";
import Button from "../../components/ui/Button.jsx";
import Input from "../../components/ui/Input.jsx";
import Modal from "../../components/ui/Modal.jsx";
import Spinner from "../../components/ui/Spinner.jsx";
import EmptyState from "../../components/ui/EmptyState.jsx";
import DomainBadge from "../../components/DomainBadge.jsx";

const EMPTY = { domain: "tenant", title: "", content: "", section: "", jurisdiction: "", source_url: "" };

export default function AdminLegalInfo() {
  const toast = useToast();
  const qc = useQueryClient();
  const [form, setForm] = useState(null); // null = closed; object = open
  const [errors, setErrors] = useState({});
  const [toDelete, setToDelete] = useState(null);

  const { data: items = [], isLoading } = useQuery({
    queryKey: ["admin", "legal-info"],
    queryFn: adminService.legalInfo.list,
  });

  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ["admin", "legal-info"] });
    qc.invalidateQueries({ queryKey: ["legal"] });
  };

  const saveMut = useMutation({
    mutationFn: (payload) =>
      payload.id
        ? adminService.legalInfo.update(payload.id, payload)
        : adminService.legalInfo.create(payload),
    onSuccess: () => {
      invalidate();
      toast.success(form?.id ? "Entry updated." : "Entry created.");
      setForm(null);
    },
    onError: (e) => toast.error(errorMessage(e, "Could not save the entry.")),
  });

  const deleteMut = useMutation({
    mutationFn: (id) => adminService.legalInfo.remove(id),
    onSuccess: () => {
      invalidate();
      toast.success("Entry deleted.");
      setToDelete(null);
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  function submit(e) {
    e.preventDefault();
    const errs = {};
    if (!form.title.trim()) errs.title = "Title is required.";
    if (!form.content.trim()) errs.content = "Content is required.";
    setErrors(errs);
    if (Object.keys(errs).length) return;
    saveMut.mutate(form);
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-serif text-3xl font-semibold text-ink-900">Legal information</h1>
          <p className="mt-1 text-slate-500">Manage the curated legal library that powers answers.</p>
        </div>
        <Button onClick={() => { setForm({ ...EMPTY }); setErrors({}); }}>
          <Plus size={16} /> New entry
        </Button>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-16">
          <Spinner size={28} />
        </div>
      ) : items.length === 0 ? (
        <EmptyState icon={BookOpen} title="No entries yet" description="Add the first legal information entry." />
      ) : (
        <div className="space-y-3">
          {items.map((item) => (
            <Card key={item.id} className="flex items-start justify-between gap-4 p-4">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <DomainBadge domain={item.domain} />
                  {item.section && (
                    <span className="text-xs font-medium text-slate-500">{item.section}</span>
                  )}
                  {item.jurisdiction && (
                    <span className="text-xs text-slate-400">· {item.jurisdiction}</span>
                  )}
                </div>
                <p className="mt-1 font-medium text-ink-900">{item.title}</p>
                <p className="mt-1 line-clamp-2 text-sm text-slate-500">{item.content}</p>
              </div>
              <div className="flex shrink-0 items-center gap-1">
                <button
                  onClick={() => { setForm({ ...item }); setErrors({}); }}
                  className="rounded-lg p-2 text-slate-400 hover:bg-slate-100 hover:text-brand-600"
                  title="Edit"
                >
                  <Pencil size={16} />
                </button>
                <button
                  onClick={() => setToDelete(item)}
                  className="rounded-lg p-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                  title="Delete"
                >
                  <Trash2 size={16} />
                </button>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Create / edit modal */}
      <Modal
        open={!!form}
        onClose={() => setForm(null)}
        title={form?.id ? "Edit entry" : "New legal information"}
        size="lg"
        footer={
          <>
            <Button variant="outline" onClick={() => setForm(null)}>Cancel</Button>
            <Button onClick={submit} loading={saveMut.isPending}>
              {form?.id ? "Save changes" : "Create entry"}
            </Button>
          </>
        }
      >
        {form && (
          <form onSubmit={submit} className="space-y-4" noValidate>
            <div>
              <label className="field-label">Domain</label>
              <select
                value={form.domain}
                onChange={(e) => setForm({ ...form, domain: e.target.value })}
                className="mt-1.5 h-11 w-full rounded-xl border border-slate-300 px-3 text-sm focus:border-brand-500 focus-visible:ring-2 focus-visible:ring-brand-500"
              >
                {DOMAINS.map((d) => (
                  <option key={d.key} value={d.key}>{d.label}</option>
                ))}
              </select>
            </div>
            <Input
              label="Title"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              error={errors.title}
            />
            <div>
              <label className="field-label">Content</label>
              <textarea
                rows={5}
                value={form.content}
                onChange={(e) => setForm({ ...form, content: e.target.value })}
                className="scroll-slim mt-1.5 w-full resize-y rounded-xl border border-slate-300 px-3 py-2.5 text-sm focus:border-brand-500 focus-visible:ring-2 focus-visible:ring-brand-500"
              />
              {errors.content && <p className="mt-1 text-xs text-rose-600">{errors.content}</p>}
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Section (optional)"
                value={form.section || ""}
                onChange={(e) => setForm({ ...form, section: e.target.value })}
                placeholder="e.g. Section 11"
              />
              <Input
                label="Jurisdiction (optional)"
                value={form.jurisdiction || ""}
                onChange={(e) => setForm({ ...form, jurisdiction: e.target.value })}
                placeholder="e.g. India"
              />
            </div>
            <Input
              label="Source URL (optional)"
              value={form.source_url || ""}
              onChange={(e) => setForm({ ...form, source_url: e.target.value })}
              placeholder="https://…"
            />
          </form>
        )}
      </Modal>

      {/* Delete confirm */}
      <Modal
        open={!!toDelete}
        onClose={() => setToDelete(null)}
        title="Delete entry?"
        footer={
          <>
            <Button variant="outline" onClick={() => setToDelete(null)}>Cancel</Button>
            <Button variant="danger" loading={deleteMut.isPending} onClick={() => deleteMut.mutate(toDelete.id)}>
              Delete
            </Button>
          </>
        }
      >
        <p className="text-sm text-slate-600">"{toDelete?.title}" will be permanently removed.</p>
      </Modal>
    </div>
  );
}
