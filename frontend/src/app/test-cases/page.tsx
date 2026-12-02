"use client";

import { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";

const API_URL = "http://127.0.0.1:8000";
const statuses = ["Correcto", "Fallido", "Bloqueado", "Pendiente", "No aplica"];

type Project = { id: number; name: string };
type TestCase = {
  id: number;
  campaign_id: number | null;
  project_id: number;
  module_page: string;
  functionality: string;
  test_case: string;
  preconditions: string;
  steps: string;
  input_data: string;
  expected_result: string;
  obtained_result: string;
  incident_type: string;
  category: string;
  status_v1: string;
  responsible: string;
  test_date: string | null;
  observations_v1: string;
  img_v1: string;
  verification: string;
  verification_date_observations: string;
  status_v2: string;
  observations_v2: string;
  status_v2_date_observations: string;
  img_v2: string;
};

type Evidence = {
  id: number;
  test_case_id: number;
  version: string;
  filename: string;
  relative_path: string;
};

const emptyForm = {
  project_id: "",
  module_page: "",
  functionality: "",
  test_case: "",
  preconditions: "",
  steps: "",
  input_data: "",
  expected_result: "",
  obtained_result: "",
  incident_type: "",
  category: "",
  status_v1: "Pendiente",
  responsible: "",
  test_date: "",
  observations_v1: "",
  img_v1: "",
  verification: "",
  verification_date_observations: "",
  status_v2: "",
  observations_v2: "",
  status_v2_date_observations: "",
  img_v2: "",
};

export default function TestCasesPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [cases, setCases] = useState<TestCase[]>([]);
  const [projectId, setProjectId] = useState("");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("Todos");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<TestCase | null>(null);
  const [form, setForm] = useState(emptyForm);
  const [evidences, setEvidences] = useState<Evidence[]>([]);
  const [evidenceVersion, setEvidenceVersion] = useState("V.1");
  const [importMessage, setImportMessage] = useState("");

  async function loadData() {
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`${API_URL}/api/projects`);
      if (!response.ok) throw new Error("No se pudieron cargar los proyectos.");
      const data: Project[] = await response.json();
      setProjects(data);
      if (!projectId && data.length) {
        const requestedProject = new URLSearchParams(window.location.search).get("project");
        const initialProject = data.find((project) => String(project.id) === requestedProject);
        setProjectId(String(initialProject?.id ?? data[0].id));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error de conexión.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadData(); }, []);

  async function loadCases(id: string) {
    if (!id) { setCases([]); return; }
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`${API_URL}/api/projects/${id}/test-cases`);
      if (!response.ok) throw new Error("No se pudieron cargar los casos.");
      setCases(await response.json());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error de conexión.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadCases(projectId); }, [projectId]);

  function openCreate() {
    setEditing(null);
    setForm({ ...emptyForm, project_id: projectId });
    setEvidences([]);
    setModalOpen(true);
  }

  function openEdit(testCase: TestCase) {
    setEditing(testCase);
    setForm({
      project_id: String(testCase.project_id),
      module_page: testCase.module_page,
      functionality: testCase.functionality,
      test_case: testCase.test_case,
      preconditions: testCase.preconditions,
      steps: testCase.steps,
      input_data: testCase.input_data,
      expected_result: testCase.expected_result,
      obtained_result: testCase.obtained_result,
      incident_type: testCase.incident_type,
      category: testCase.category,
      status_v1: testCase.status_v1,
      responsible: testCase.responsible,
      test_date: testCase.test_date || "",
      observations_v1: testCase.observations_v1,
      img_v1: testCase.img_v1,
      verification: testCase.verification,
      verification_date_observations: testCase.verification_date_observations,
      status_v2: testCase.status_v2,
      observations_v2: testCase.observations_v2,
      status_v2_date_observations: testCase.status_v2_date_observations,
      img_v2: testCase.img_v2,
    });
    loadEvidences(testCase.id);
    setModalOpen(true);
  }

  async function loadEvidences(testCaseId: number) {
    try {
      const response = await fetch(`${API_URL}/api/test-cases/${testCaseId}/evidences`);
      if (response.ok) setEvidences(await response.json());
    } catch {
      setEvidences([]);
    }
  }

  async function uploadEvidence(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!editing) return;
    const input = event.currentTarget.elements.namedItem("evidence") as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;

    const body = new FormData();
    body.append("version", evidenceVersion);
    body.append("file", file);
    try {
      const response = await fetch(`${API_URL}/api/test-cases/${editing.id}/evidences`, {
        method: "POST",
        body,
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "No se pudo subir la evidencia.");
      await loadEvidences(editing.id);
      input.value = "";
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al subir evidencia.");
    }
  }

  async function deleteEvidence(evidence: Evidence) {
    if (!editing || !window.confirm("¿Eliminar esta evidencia?")) return;
    const response = await fetch(`${API_URL}/api/evidences/${evidence.id}`, { method: "DELETE" });
    if (response.ok) await loadEvidences(editing.id);
  }

  async function saveCase(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!form.project_id) {
      setError("Selecciona un proyecto.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      const payload = {
        ...form,
        project_id: Number(form.project_id),
        test_date: form.test_date || null,
      };
      const response = await fetch(
        editing
          ? `${API_URL}/api/test-cases/${editing.id}`
          : `${API_URL}/api/projects/${projectId}/test-cases`,
        {
          method: editing ? "PUT" : "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }
      );
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "No se pudo guardar el caso.");
      setModalOpen(false);
      await loadCases(projectId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al guardar.");
    } finally {
      setSaving(false);
    }
  }

  async function deleteCase(testCase: TestCase) {
    if (!window.confirm("¿Eliminar este caso de prueba?")) return;
    try {
      const response = await fetch(`${API_URL}/api/test-cases/${testCase.id}`, { method: "DELETE" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "No se pudo eliminar el caso.");
      await loadCases(projectId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al eliminar.");
    }
  }

  async function importExcel(file: File) {
    if (!projectId) return;
    setError("");
    setImportMessage("");
    const body = new FormData();
    body.append("file", file);
    try {
      const response = await fetch(
        `${API_URL}/api/projects/${projectId}/test-cases/import-excel`,
        { method: "POST", body }
      );
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "No se pudo importar el Excel.");
      setImportMessage(`Importados ${data.imported} casos.${data.errors?.length ? ` Avisos: ${data.errors.join(" ")}` : ""}`);
      await loadCases(projectId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al importar Excel.");
    }
  }

  const filtered = cases.filter((testCase) => {
    const matchesSearch = `${testCase.module_page} ${testCase.functionality} ${testCase.test_case} ${testCase.responsible}`
      .toLowerCase()
      .includes(search.toLowerCase());
    const matchesStatus = statusFilter === "Todos" || testCase.status_v1 === statusFilter;
    return matchesSearch && matchesStatus;
  });

  function statusClass(status: string) {
    if (status === "Correcto") return "bg-emerald-500/15 text-emerald-400";
    if (status === "Fallido") return "bg-red-500/15 text-red-400";
    if (status === "Bloqueado") return "bg-orange-500/15 text-orange-400";
    if (status === "No aplica") return "bg-gray-500/15 text-gray-400";
    return "bg-yellow-500/15 text-yellow-400";
  }

  const inputClass = "w-full rounded-lg border border-[#354338] bg-[#101311] px-3 py-2.5 text-sm outline-none focus:border-emerald-500";

  return (
    <AppShell breadcrumb="Casos de prueba">
      <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold">Casos de prueba</h1>
          <p className="mt-2 text-sm text-gray-400">Plantilla de pruebas del proyecto, lista para completar y descargar.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <a
            href={projectId ? `${API_URL}/api/projects/${projectId}/export/excel` : undefined}
            className="rounded-lg border border-emerald-500/30 px-4 py-3 text-sm text-emerald-400 hover:bg-emerald-500/10"
          >
            Descargar Excel completo
          </a>
          <a
            href={projectId ? `${API_URL}/api/projects/${projectId}/test-cases/template` : undefined}
            className="rounded-lg border border-[#354338] px-4 py-3 text-sm hover:bg-[#28332b]"
          >
            Descargar plantilla vacía
          </a>
          <a
            href={projectId ? `${API_URL}/api/projects/${projectId}/report/pdf` : undefined}
            className="rounded-lg border border-[#354338] px-4 py-3 text-sm hover:bg-[#28332b]"
          >
            Descargar informe PDF
          </a>
          <a
            href={projectId ? `${API_URL}/api/projects/${projectId}/report/word` : undefined}
            className="rounded-lg border border-[#354338] px-4 py-3 text-sm hover:bg-[#28332b]"
          >
            Informe Word
          </a>
          <label className="cursor-pointer rounded-lg border border-[#354338] px-4 py-3 text-sm hover:bg-[#28332b]">
            Importar Excel
            <input
              type="file"
              accept=".xlsx"
              className="hidden"
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (file) void importExcel(file);
                event.currentTarget.value = "";
              }}
            />
          </label>
          <button onClick={openCreate} disabled={!projectId} className="rounded-lg bg-emerald-500 px-5 py-3 text-sm font-semibold text-[#07120b] disabled:opacity-50">
            + Nuevo caso
          </button>
        </div>
      </header>

      {error && <div className="mb-6 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">{error}</div>}
      {importMessage && <div className="mb-6 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 text-sm text-emerald-300">{importMessage}</div>}

      <div className="mb-6 grid gap-4 sm:grid-cols-3">
        <select value={projectId} onChange={(e) => setProjectId(e.target.value)} className={inputClass}>
          <option value="">Selecciona un proyecto</option>
          {projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}
        </select>
        <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Buscar casos..." className={inputClass} />
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className={inputClass}>
          <option value="Todos">Todos los estados</option>
          {statuses.map((status) => <option key={status} value={status}>{status}</option>)}
        </select>
      </div>

      <section className="overflow-hidden rounded-xl border border-[#29372d] bg-[#171e19]">
        <div className="border-b border-[#29372d] px-6 py-5">
          <h2 className="font-semibold">Listado de casos</h2>
          <p className="mt-1 text-xs text-gray-500">{filtered.length} resultados</p>
        </div>
        {loading ? (
          <div className="p-12 text-center text-sm text-gray-400">Cargando casos...</div>
        ) : filtered.length === 0 ? (
          <div className="p-12 text-center">
            <p className="font-medium">No hay casos de prueba</p>
            <p className="mt-2 text-sm text-gray-500">Crea un caso aquí o importa la plantilla Excel del proyecto.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px] text-left text-sm">
              <thead className="border-b border-[#29372d] text-xs uppercase text-gray-500">
                <tr>
                  <th className="px-5 py-3">ID</th>
                  <th className="px-5 py-3">Módulo / Página</th>
                  <th className="px-5 py-3">Funcionalidad / Caso</th>
                  <th className="px-5 py-3">Resultado obtenido</th>
                  <th className="px-5 py-3">Estado V.1</th>
                  <th className="px-5 py-3">Responsable</th>
                  <th className="px-5 py-3">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#29372d]">
                {filtered.map((testCase) => (
                  <tr key={testCase.id} className="align-top hover:bg-white/[0.02]">
                    <td className="px-5 py-4 text-gray-500">{testCase.id}</td>
                    <td className="px-5 py-4">{testCase.module_page || "—"}</td>
                    <td className="max-w-sm px-5 py-4">
                      <p className="font-medium">{testCase.functionality || "Sin funcionalidad"}</p>
                      <p className="mt-1 text-xs text-gray-500">{testCase.test_case || "Sin descripción"}</p>
                    </td>
                    <td className="max-w-sm px-5 py-4 text-gray-400">{testCase.obtained_result || "—"}</td>
                    <td className="px-5 py-4">
                      <span className={`whitespace-nowrap rounded-full px-3 py-1 text-xs ${statusClass(testCase.status_v1)}`}>{testCase.status_v1}</span>
                    </td>
                    <td className="px-5 py-4 text-gray-400">{testCase.responsible || "—"}</td>
                    <td className="px-5 py-4">
                      <div className="flex gap-2">
                        <button onClick={() => openEdit(testCase)} className="rounded-lg border border-[#354338] px-3 py-2 text-xs">Editar</button>
                        <button onClick={() => deleteCase(testCase)} className="rounded-lg border border-red-500/30 px-3 py-2 text-xs text-red-400">Eliminar</button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/70 p-4">
          <div className="my-auto max-h-[92vh] w-full max-w-5xl overflow-y-auto rounded-2xl border border-[#354338] bg-[#171e19] p-6">
            <div className="mb-6 flex items-center justify-between">
              <h2 className="text-xl font-bold">{editing ? "Editar caso de prueba" : "Nuevo caso de prueba"}</h2>
              <button onClick={() => setModalOpen(false)} className="text-xl text-gray-500">×</button>
            </div>
            <form onSubmit={saveCase} className="space-y-5">
              <div className="grid gap-4 md:grid-cols-2">
                <div>
                  <label className="mb-2 block text-sm">Proyecto *</label>
                  <select required value={form.project_id} onChange={(e) => setForm({ ...form, project_id: e.target.value })} className={inputClass}>
                    {projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}
                  </select>
                </div>
                <div>
                  <label className="mb-2 block text-sm">Estado V.1</label>
                  <select value={form.status_v1} onChange={(e) => setForm({ ...form, status_v1: e.target.value })} className={inputClass}>
                    {statuses.map((status) => <option key={status} value={status}>{status}</option>)}
                  </select>
                </div>
              </div>

              {[
                ["module_page", "Módulo / Página"],
                ["functionality", "Funcionalidad"],
                ["responsible", "Responsable"],
                ["incident_type", "Tipo de incidencia"],
                ["category", "Categoría"],
              ].map(([key, label]) => (
                <div key={key}>
                  <label className="mb-2 block text-sm">{label}</label>
                  <input value={(form as unknown as Record<string, string>)[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} className={inputClass} />
                </div>
              ))}

              {[
                ["test_case", "Caso de prueba"],
                ["preconditions", "Precondiciones"],
                ["steps", "Pasos a seguir"],
                ["input_data", "Datos de entrada"],
                ["expected_result", "Resultado esperado"],
                ["obtained_result", "Resultado obtenido"],
                ["observations_v1", "Observaciones V.1"],
                ["verification", "Verificación"],
                ["verification_date_observations", "Observaciones fecha verificación"],
                ["status_v2", "Estado V.2"],
                ["observations_v2", "Observaciones V.2"],
                ["status_v2_date_observations", "Fecha estado V.2 y observaciones"],
              ].map(([key, label]) => (
                <div key={key}>
                  <label className="mb-2 block text-sm">{label}</label>
                  <textarea rows={3} value={(form as unknown as Record<string, string>)[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} className={inputClass} />
                </div>
              ))}

              <div className="grid gap-4 md:grid-cols-3">
                <div>
                  <label className="mb-2 block text-sm">Fecha</label>
                  <input type="date" value={form.test_date} onChange={(e) => setForm({ ...form, test_date: e.target.value })} className={inputClass} />
                </div>
                <div>
                  <label className="mb-2 block text-sm">IMG V.1</label>
                  <input value={form.img_v1} onChange={(e) => setForm({ ...form, img_v1: e.target.value })} placeholder="Ruta o nombre de archivo" className={inputClass} />
                </div>
                <div>
                  <label className="mb-2 block text-sm">IMG V.2</label>
                  <input value={form.img_v2} onChange={(e) => setForm({ ...form, img_v2: e.target.value })} placeholder="Ruta o nombre de archivo" className={inputClass} />
                </div>
              </div>

              {editing && (
                <div className="rounded-xl border border-[#29372d] p-4">
                  <h3 className="mb-3 font-semibold">Evidencias</h3>
                  <form onSubmit={uploadEvidence} className="mb-4 flex flex-wrap gap-3">
                    <select value={evidenceVersion} onChange={(e) => setEvidenceVersion(e.target.value)} className={inputClass}>
                      <option value="V.1">Versión V.1</option>
                      <option value="V.2">Versión V.2</option>
                    </select>
                    <input name="evidence" type="file" accept="image/*" className="min-w-52 text-sm" />
                    <button type="submit" className="rounded-lg border border-emerald-500/40 px-4 py-2 text-sm text-emerald-400">Subir imagen</button>
                  </form>
                  {evidences.length === 0 ? (
                    <p className="text-sm text-gray-500">No hay evidencias asociadas.</p>
                  ) : (
                    <div className="grid gap-3 sm:grid-cols-2">
                      {evidences.map((evidence) => (
                        <div key={evidence.id} className="flex items-center justify-between rounded-lg border border-[#29372d] p-3">
                          <div className="min-w-0">
                            <p className="truncate text-sm">{evidence.filename}</p>
                            <p className="text-xs text-gray-500">{evidence.version}</p>
                          </div>
                          <div className="flex gap-2">
                            <a href={`${API_URL}/api/evidences/${evidence.id}/file`} target="_blank" className="text-sm text-emerald-400">Ver</a>
                            <button type="button" onClick={() => deleteEvidence(evidence)} className="text-sm text-red-400">Eliminar</button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {error && <div className="rounded-lg bg-red-500/10 p-3 text-sm text-red-300">{error}</div>}
              <div className="flex justify-end gap-3 border-t border-[#29372d] pt-5">
                <button type="button" onClick={() => setModalOpen(false)} className="rounded-lg border border-[#354338] px-4 py-2.5 text-sm">Cancelar</button>
                <button type="submit" disabled={saving} className="rounded-lg bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-[#07120b] disabled:opacity-50">{saving ? "Guardando..." : "Guardar caso"}</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </AppShell>
  );
}
