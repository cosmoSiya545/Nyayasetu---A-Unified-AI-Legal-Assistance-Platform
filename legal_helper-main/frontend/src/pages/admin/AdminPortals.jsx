import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, Pencil, Trash2, Building2, ExternalLink } from "lucide-react";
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

const EMPTY = { name: "", domain: "tenant", description: "", url: "", steps: [], required_documents: [] };

const linesToList = (s) => s.split("\n").map((x) => x.trim()).filter(Boolean);
const listToLines = (arr) => (Array.isArray(arr) ? arr.join("\n") : "");

export default function AdminPortals() {
  const toast = useToast();
  const qc = useQueryClient();
  const [form, setForm] = useState(null);
  const [errors, setErrors] = useState({});
  const [toDelete, setToDelete] = useState(null);
  // Keep the raw textarea strings so typing newlines feels natural.
  const [stepsText, setStepsText] = useState("");
  const [docsText, setDocsText] = useState("");

  const { data: portals = [], isLoading } = useQuery({
    queryKey: ["admin", "portals"],
    queryFn: adminService.portals.list,
  });

  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ["admin", "portals"] });
    qc.invalidateQueries({ queryKey: ["portals"] });
  };

  function openForm(portal) {
    const base = portal ? { ...portal } : { ...EMPTY };
    setForm(base);
    setStepsText(listToLines(base.steps));
    setDocsText(listToLines(base.required_documents));
    setErrors({});
  }

  const saveMut = useMutation({
    mutationFn: (payload) =>
      payload.id
        ? adminService.portals.update(payload.id, payload)
        : adminService.portals.create(payload),
    onSuccess: () => {
      invalidate();
      toast.success(form?.id ? "Portal updated." : "Portal created.");
      setForm(null);
    },
    onError: (e) => toast.error(errorMessage(e, "Could not save the portal.")),
  });

  const deleteMut = useMutation({
    mutationFn: (id) => adminService.portals.remove(id),
    onSuccess: () => {
      invalidate();
      toast.success("Portal deleted.");
      setToDelete(null);
    },
    onError: (e) => toast.error(errorMessage(e)),
  });

  function submit(e) {
    e.preventDefault();
    const errs = {};
    if (!form.name.trim()) errs.name = "Name is required.";
    setErrors(errs);
    if (Object.keys(errs).length) return;
    saveMut.mutate({
      ...form,
      steps: linesToList(stepsText),
      required_documents: linesToList(docsText),
    });
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-serif text-3xl font-semibold text-ink-900">Portals</h1>
          <p className="mt-1 text-slate-500">Manage the government portals shown to users.</p>
        </div>
        <Button onClick={() => openForm(null)}>
          <Plus size={16} /> New portal
        </Button>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-16">
          <Spinner size={28} />
        </div>
      ) : portals.length === 0 ? (
        <EmptyState icon={Building2} title="No portals yet" description="Add the first government portal." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {portals.map((p) => (
            <Card key={p.id} className="flex flex-col p-4">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <DomainBadge domain={p.domain} />
                  <p className="mt-1.5 font-medium text-ink-900">{p.name}</p>
                </div>
                <div className="flex shrink-0 items-center gap-1">
                  <button
                    onClick={() => openForm(p)}
                    className="rounded-lg p-2 text-slate-400 hover:bg-slate-100 hover:text-brand-600"
                    title="Edit"
                  >
                    <Pencil size={16} />
                  </button>
                  <button
                    onClick={() => setToDelete(p)}
                    className="rounded-lg p-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                    title="Delete"
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
              </div>
              {p.description && <p className="mt-2 line-clamp-2 text-sm text-slate-500">{p.description}</p>}
              <div className="mt-2 flex items-center gap-3 text-xs text-slate-400">
                <span>{p.steps?.length || 0} steps</span>
                <span>{p.required_documents?.length || 0} documents</span>
                {p.url && (
                  <a href={p.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-brand-600 hover:text-brand-700">
                    Link <ExternalLink size={11} />
                  </a>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Create / edit modal */}
      <Modal
        open={!!form}
        onClose={() => setForm(null)}
        title={form?.id ? "Edit portal" : "New portal"}
        size="lg"
        footer={
          <>
            <Button variant="outline" onClick={() => setForm(null)}>Cancel</Button>
            <Button onClick={submit} loading={saveMut.isPending}>
              {form?.id ? "Save changes" : "Create portal"}
            </Button>
          </>
        }
      >
        {form && (
          <form onSubmit={submit} className="space-y-4" noValidate>
            <Input
              label="Portal name"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              error={errors.name}
            />
            <div className="grid gap-4 sm:grid-cols-2">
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
                label="URL"
                value={form.url || ""}
                onChange={(e) => setForm({ ...form, url: e.target.value })}
                placeholder="https://…"
              />
            </div>
            <div>
              <label className="field-label">Description</label>
              <textarea
                rows={2}
                value={form.description || ""}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                className="scroll-slim mt-1.5 w-full resize-y rounded-xl border border-slate-300 px-3 py-2.5 text-sm focus:border-brand-500 focus-visible:ring-2 focus-visible:ring-brand-500"
              />
            </div>
            <div>
              <label className="field-label">Steps <span className="font-normal text-slate-400">(one per line)</span></label>
              <textarea
                rows={4}
                value={stepsText}
                onChange={(e) => setStepsText(e.target.value)}
                placeholder={"Visit the portal\nCreate an account\nFill the form"}
                className="scroll-slim mt-1.5 w-full resize-y rounded-xl border border-slate-300 px-3 py-2.5 text-sm focus:border-brand-500 focus-visible:ring-2 focus-visible:ring-brand-500"
              />
            </div>
            <div>
              <label className="field-label">Required documents <span className="font-normal text-slate-400">(one per line)</span></label>
              <textarea
                rows={3}
                value={docsText}
                onChange={(e) => setDocsText(e.target.value)}
                placeholder={"Identity proof\nAddress proof"}
                className="scroll-slim mt-1.5 w-full resize-y rounded-xl border border-slate-300 px-3 py-2.5 text-sm focus:border-brand-500 focus-visible:ring-2 focus-visible:ring-brand-500"
              />
            </div>
          </form>
        )}
      </Modal>

      {/* Delete confirm */}
      <Modal
        open={!!toDelete}
        onClose={() => setToDelete(null)}
        title="Delete portal?"
        footer={
          <>
            <Button variant="outline" onClick={() => setToDelete(null)}>Cancel</Button>
            <Button variant="danger" loading={deleteMut.isPending} onClick={() => deleteMut.mutate(toDelete.id)}>
              Delete
            </Button>
          </>
        }
      >
        <p className="text-sm text-slate-600">"{toDelete?.name}" will be permanently removed.</p>
      </Modal>
    </div>
  );
}
