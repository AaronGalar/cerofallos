"use client";

import { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";

const API_URL = "http://127.0.0.1:8000";

type Report = {
  id: number;
  application_name: string;
  module: string;
  version: string;
  environment: string;
  tests_performed: string;
  result: string;
  incidents: string;
  evidence: string;
  observations: string;
  qa_rating: string;
  developer_summary: string;
  source_document: string;
  draft: boolean;
};

type Evidence = { id: number; filename: string; relative_path: string };
type ReportForm = Omit<Report, "id">;
type ReportTextKey = Exclude<keyof ReportForm, "draft">;

const emptyReport: ReportForm = {
  application_name: "",
  module: "",
  version: "",
  environment: "",
  tests_performed: "",
  result: "",
  incidents: "",
  evidence: "",
  observations: "",
  qa_rating: "",
  developer_summary: "",
  source_document: "",
  draft: true,
};

const textFields: Array<{ key: ReportTextKey; label: string }> = [
  { key: "tests_performed", label: "Qué se ha probado" },
  { key: "result", label: "Qué ha ocurrido / resultado" },
  { key: "incidents", label: "Incidencias para desarrollo" },
  { key: "evidence", label: "Descripción de evidencias" },
  { key: "observations", label: "Notas originales / observaciones" },
  { key: "developer_summary", label: "Resumen editable para desarrollo" },
  { key: "qa_rating", label: "Opinión personal del QA (privada/opcional)" },
];

export default function ReportsPage() {
  const [reports, setReports] = useState<Report[]>([]);
  const [editing, setEditing] = useState<number | null>(null);
  const [form, setForm] = useState<ReportForm>(emptyReport);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [selectedImages, setSelectedImages] = useState<File[]>([]);
  const [evidences, setEvidences] = useState<Evidence[]>([]);

  async function loadReports() {
    try {
      const response = await fetch(`${API_URL}/api/quick-reports`);
      if (!response.ok) throw new Error("No se pudieron cargar los informes.");
      setReports(await response.json());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error de conexión.");
    }
  }

  useEffect(() => { void loadReports(); }, []);

  async function uploadSelectedImages(reportId: number) {
    if (!selectedImages.length) return;
    const body = new FormData();
    selectedImages.forEach((image) => body.append("files", image));
    const response = await fetch(`${API_URL}/api/quick-reports/${reportId}/evidences`, {
      method: "POST",
      body,
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "No se pudieron guardar las imágenes.");
  }

  async function saveReport(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setMessage("");
    setLoading(true);
    try {
      const response = await fetch(
        editing ? `${API_URL}/api/quick-reports/${editing}` : `${API_URL}/api/quick-reports`,
        {
          method: editing ? "PUT" : "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(form),
        }
      );
      const data: Report = await response.json();
      if (!response.ok) throw new Error((data as unknown as { detail?: string }).detail || "No se pudo guardar el informe.");
      await uploadSelectedImages(data.id);
      setSelectedImages([]);
      setEditing(data.id);
      setForm({ ...data, draft: data.draft === true });
      await loadReportEvidences(data.id);
      await loadReports();
      setMessage("Informe guardado. Ya puedes corregir el texto y descargarlo.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al guardar.");
    } finally {
      setLoading(false);
    }
  }

  async function prepareText() {
    setError("");
    setMessage("");
    setLoading(true);
    try {
      const response = await fetch(`${API_URL}/api/quick-reports/prepare-text`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "No se pudo corregir el texto.");
      setForm({
        ...form,
        tests_performed: data.tests_performed,
        result: data.result,
        incidents: data.incidents,
        evidence: data.evidence,
        observations: data.observations,
        developer_summary: data.developer_summary,
      });
      setMessage("Texto corregido localmente. Revisa y edita el resumen antes de guardar.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error de corrección.");
    } finally {
      setLoading(false);
    }
  }

  async function importWord(file: File) {
    setError("");
    setMessage("");
    setLoading(true);
    const body = new FormData();
    body.append("file", file);
    try {
      const response = await fetch(`${API_URL}/api/quick-reports/import-word`, {
        method: "POST",
        body,
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "No se pudo importar el Word.");
      const report: Report = data.report;
      setEditing(report.id);
      setForm({ ...report, draft: true });
      await loadReportEvidences(report.id);
      setMessage(`Word importado. Se extrajo el texto y ${data.image_count} imagen(es). Completa el resumen y revisa el contenido.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al importar el Word.");
    } finally {
      setLoading(false);
    }
  }

  async function loadReportEvidences(reportId: number) {
    const response = await fetch(`${API_URL}/api/quick-reports/${reportId}/evidences`);
    if (response.ok) setEvidences(await response.json());
  }

  async function editReport(report: Report) {
    setEditing(report.id);
    setForm({ ...report, draft: report.draft === true });
    setSelectedImages([]);
    await loadReportEvidences(report.id);
  }

  async function deleteReport(report: Report) {
    if (!window.confirm("¿Eliminar este informe y sus archivos adjuntos?")) return;
    const response = await fetch(`${API_URL}/api/quick-reports/${report.id}`, { method: "DELETE" });
    if (!response.ok) {
      setError("No se pudo eliminar el informe.");
      return;
    }
    if (editing === report.id) {
      setEditing(null);
      setForm(emptyReport);
      setEvidences([]);
    }
    await loadReports();
  }

  function newReport() {
    setEditing(null);
    setForm(emptyReport);
    setEvidences([]);
    setSelectedImages([]);
    setMessage("");
  }

  const inputClass = "w-full rounded-lg border border-[#354338] bg-[#101311] px-3 py-2.5 text-sm outline-none focus:border-emerald-500";

  return (
    <AppShell breadcrumb="Informes">
      <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold">Convertir notas en informe</h1>
          <p className="mt-2 text-sm text-gray-400">
            Escribe lo ocurrido o importa un Word. Corrige el texto, prepara el resumen para desarrollo y descarga el informe.
          </p>
        </div>
        <label className="cursor-pointer rounded-lg border border-blue-500/30 px-4 py-3 text-sm text-blue-300 hover:bg-blue-500/10">
          {loading ? "Procesando..." : "Importar Word (.docx)"}
          <input
            type="file"
            accept=".docx"
            className="hidden"
            disabled={loading}
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void importWord(file);
              event.currentTarget.value = "";
            }}
          />
        </label>
      </header>

      {error && <div className="mb-5 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">{error}</div>}
      {message && <div className="mb-5 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 text-sm text-emerald-300">{message}</div>}

      <div className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">
        <form onSubmit={saveReport} className="space-y-5 rounded-xl border border-[#29372d] bg-[#171e19] p-6">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold">{editing ? "Editar informe" : "Nuevo informe"}</h2>
            {editing && <button type="button" onClick={newReport} className="text-sm text-gray-400 hover:text-white">Nuevo</button>}
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            {([
              ["application_name", "Aplicación"],
              ["module", "Módulo / funcionalidad"],
              ["version", "Versión"],
              ["environment", "Entorno"],
            ] as Array<[ReportTextKey, string]>).map(([key, label]) => (
              <div key={key}>
                <label className="mb-2 block text-sm">{label}</label>
                <input value={form[key] as string} onChange={(event) => setForm({ ...form, [key]: event.target.value })} className={inputClass} />
              </div>
            ))}
          </div>

          {textFields.map(({ key, label }) => (
            <div key={key}>
              <label className="mb-2 block text-sm">{label}</label>
              <textarea
                rows={key === "developer_summary" ? 5 : 3}
                value={form[key] as string}
                onChange={(event) => setForm({ ...form, [key]: event.target.value })}
                className={inputClass}
              />
            </div>
          ))}

          <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-4">
            <p className="font-medium text-amber-300">Recordatorio de evidencias</p>
            <p className="mt-1 text-sm text-gray-400">Si describes un fallo, adjunta capturas o imágenes para que desarrollo pueda reproducirlo.</p>
            <input
              type="file"
              multiple
              accept=".png,.jpg,.jpeg,image/png,image/jpeg"
              onChange={(event) => setSelectedImages(Array.from(event.target.files ?? []))}
              className="mt-3 block w-full text-sm text-gray-300"
            />
            {selectedImages.length > 0 && <p className="mt-2 text-xs text-gray-500">{selectedImages.length} imagen(es) pendiente(s) de guardar.</p>}
            {evidences.length > 0 && (
              <ul className="mt-3 space-y-1 text-sm">
                {evidences.map((evidence) => (
                  <li key={evidence.id}>
                    <a
                      className="text-emerald-400 hover:underline"
                      href={`${API_URL}/api/quick-reports/${editing}/evidences/${evidence.id}/file`}
                      target="_blank"
                    >
                      {evidence.filename}
                    </a>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <label className="flex items-center gap-2 text-sm text-gray-300">
            <input type="checkbox" checked={form.draft} onChange={(event) => setForm({ ...form, draft: event.target.checked })} />
            Mantener como borrador
          </label>

          <div className="flex flex-wrap gap-3 border-t border-[#29372d] pt-5">
            <button type="button" onClick={prepareText} disabled={loading} className="rounded-lg border border-blue-500/30 px-4 py-2.5 text-sm text-blue-300 disabled:opacity-50">
              Corregir texto y generar resumen
            </button>
            <button type="submit" disabled={loading} className="rounded-lg bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-[#07120b] disabled:opacity-50">
              {loading ? "Guardando..." : "Guardar informe"}
            </button>
          </div>
        </form>

        <section className="h-fit rounded-xl border border-[#29372d] bg-[#171e19]">
          <div className="border-b border-[#29372d] px-6 py-5"><h2 className="font-semibold">Informes guardados</h2></div>
          {reports.length === 0 ? (
            <div className="p-10 text-center text-sm text-gray-500">Aún no hay informes.</div>
          ) : (
            <div className="divide-y divide-[#29372d]">
              {reports.map((report) => (
                <article key={report.id} className="p-5">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h3 className="font-semibold">{report.application_name || "Aplicación sin nombre"}</h3>
                      <p className="mt-1 text-sm text-gray-500">{report.module || "Sin módulo"} · {report.version || "Sin versión"} · {report.environment || "Sin entorno"}</p>
                    </div>
                    <span className="rounded-full bg-emerald-500/10 px-3 py-1 text-xs text-emerald-400">{report.draft ? "Borrador" : "Final"}</span>
                  </div>
                  <p className="mt-3 line-clamp-3 text-sm text-gray-400">{report.developer_summary || report.result}</p>
                  <div className="mt-4 flex flex-wrap gap-2">
                    <button onClick={() => void editReport(report)} className="rounded-lg border border-[#354338] px-3 py-2 text-sm">Abrir</button>
                    <a href={`${API_URL}/api/quick-reports/${report.id}/export/pdf`} className="rounded-lg border border-emerald-500/30 px-3 py-2 text-sm text-emerald-400">Descargar PDF</a>
                    <a href={`${API_URL}/api/quick-reports/${report.id}/export/word`} className="rounded-lg border border-emerald-500/30 px-3 py-2 text-sm text-emerald-400">Descargar Word</a>
                    <button onClick={() => void deleteReport(report)} className="rounded-lg border border-red-500/30 px-3 py-2 text-sm text-red-400">Eliminar</button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>
      </div>
    </AppShell>
  );
}
