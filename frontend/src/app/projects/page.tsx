"use client";

import { useEffect, useMemo, useState } from "react";
import AppShell from "@/components/AppShell";

type Project = { id: number; name: string; description: string; created_at: string; updated_at: string };
const API_URL = "http://127.0.0.1:8000";

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Project | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");

  async function loadProjects() {
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`${API_URL}/api/projects`, { cache: "no-store" });
      if (!response.ok) throw new Error("No se pudieron cargar los proyectos.");
      setProjects(await response.json());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error de conexión.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadProjects(); }, []);

  const filtered = useMemo(() => {
    const term = search.toLowerCase().trim();
    return projects.filter((project) =>
      `${project.name} ${project.description}`.toLowerCase().includes(term)
    );
  }, [projects, search]);

  function openCreate() {
    setEditing(null);
    setName("");
    setDescription("");
    setError("");
    setModalOpen(true);
  }

  function openEdit(project: Project) {
    setEditing(project);
    setName(project.name);
    setDescription(project.description);
    setError("");
    setModalOpen(true);
  }

  async function saveProject(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!name.trim()) {
      setError("El nombre del proyecto es obligatorio.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      const response = await fetch(
        editing ? `${API_URL}/api/projects/${editing.id}` : `${API_URL}/api/projects`,
        {
          method: editing ? "PUT" : "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ name: name.trim(), description: description.trim() }),
        }
      );
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "No se pudo guardar el proyecto.");
      setModalOpen(false);
      await loadProjects();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al guardar.");
    } finally {
      setSaving(false);
    }
  }

  async function deleteProject(project: Project) {
    if (!window.confirm(`¿Eliminar "${project.name}"? Esta acción no se puede deshacer.`)) return;
    try {
      const response = await fetch(`${API_URL}/api/projects/${project.id}`, { method: "DELETE" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "No se pudo eliminar el proyecto.");
      await loadProjects();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al eliminar.");
    }
  }

  return (
    <AppShell breadcrumb="Proyectos">
      <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold">Mis proyectos</h1>
          <p className="mt-2 text-sm text-gray-400">Organiza y administra tus proyectos de testing.</p>
        </div>
        <button onClick={openCreate} className="rounded-lg bg-emerald-500 px-5 py-3 text-sm font-semibold text-[#07120b] hover:bg-emerald-400">
          + Nuevo proyecto
        </button>
      </header>

      {error && !modalOpen && (
        <div className="mb-6 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">{error}</div>
      )}

      <div className="mb-6 grid gap-4 sm:grid-cols-2">
        <div className="rounded-xl border border-[#29372d] bg-[#171e19] p-5">
          <p className="text-sm text-gray-400">Total de proyectos</p>
          <p className="mt-3 text-3xl font-bold">{projects.length}</p>
        </div>
        <div className="rounded-xl border border-[#29372d] bg-[#171e19] p-5">
          <p className="text-sm text-gray-400">Resultados de búsqueda</p>
          <p className="mt-3 text-3xl font-bold">{filtered.length}</p>
        </div>
      </div>

      <input
        type="search"
        value={search}
        onChange={(event) => setSearch(event.target.value)}
        placeholder="Buscar proyectos por nombre o descripción..."
        className="mb-6 w-full rounded-xl border border-[#29372d] bg-[#171e19] px-5 py-4 text-sm outline-none placeholder:text-gray-600 focus:border-emerald-500"
      />

      <section className="overflow-hidden rounded-xl border border-[#29372d] bg-[#171e19]">
        <div className="border-b border-[#29372d] px-6 py-5"><h2 className="font-semibold">Listado de proyectos</h2></div>
        {loading ? (
          <div className="p-12 text-center text-sm text-gray-400">Cargando proyectos...</div>
        ) : filtered.length === 0 ? (
          <div className="p-12 text-center">
            <p className="font-medium">{search ? "No se encontraron proyectos" : "Todavía no tienes proyectos"}</p>
            {!search && <button onClick={openCreate} className="mt-5 rounded-lg border border-emerald-500/40 px-4 py-2 text-sm text-emerald-400">Crear mi primer proyecto</button>}
          </div>
        ) : (
          <div className="divide-y divide-[#29372d]">
            {filtered.map((project) => (
              <article key={project.id} className="flex flex-col justify-between gap-5 p-6 sm:flex-row sm:items-center">
                <div className="min-w-0">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-500/10 text-emerald-400">▣</div>
                    <div><h3 className="font-semibold">{project.name}</h3><p className="mt-1 text-xs text-gray-500">Proyecto #{project.id}</p></div>
                  </div>
                  <p className="mt-4 text-sm text-gray-400">{project.description || "Sin descripción"}</p>
                </div>
                <div className="flex gap-2">
                  <a
                    href={`/test-cases?project=${project.id}`}
                    className="rounded-lg border border-[#354338] px-4 py-2 text-sm hover:bg-[#28332b]"
                  >
                    Casos de prueba
                  </a>
                  <a
                    href={`${API_URL}/api/projects/${project.id}/export/excel`}
                    className="rounded-lg border border-emerald-500/30 px-4 py-2 text-sm text-emerald-400 hover:bg-emerald-500/10"
                  >
                    Descargar casos
                  </a>
                  <a
                    href={`${API_URL}/api/projects/${project.id}/report/pdf`}
                    className="rounded-lg border border-[#354338] px-4 py-2 text-sm hover:bg-[#28332b]"
                  >
                    Informe
                  </a>
                  <button onClick={() => openEdit(project)} className="rounded-lg border border-[#354338] px-4 py-2 text-sm hover:bg-[#28332b]">Editar</button>
                  <button onClick={() => deleteProject(project)} className="rounded-lg border border-red-500/30 px-4 py-2 text-sm text-red-400 hover:bg-red-500/10">Eliminar</button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="w-full max-w-lg rounded-2xl border border-[#354338] bg-[#171e19] p-6">
            <div className="mb-6 flex items-center justify-between">
              <h2 className="text-xl font-bold">{editing ? "Editar proyecto" : "Nuevo proyecto"}</h2>
              <button onClick={() => setModalOpen(false)} className="text-xl text-gray-500">×</button>
            </div>
            <form onSubmit={saveProject} className="space-y-5">
              <div>
                <label className="mb-2 block text-sm">Nombre del proyecto *</label>
                <input autoFocus required maxLength={150} value={name} onChange={(e) => setName(e.target.value)} className="w-full rounded-lg border border-[#354338] bg-[#101311] px-4 py-3 text-sm outline-none focus:border-emerald-500" />
              </div>
              <div>
                <label className="mb-2 block text-sm">Descripción</label>
                <textarea rows={4} maxLength={5000} value={description} onChange={(e) => setDescription(e.target.value)} className="w-full resize-none rounded-lg border border-[#354338] bg-[#101311] px-4 py-3 text-sm outline-none focus:border-emerald-500" />
              </div>
              {error && <div className="rounded-lg bg-red-500/10 p-3 text-sm text-red-300">{error}</div>}
              <div className="flex justify-end gap-3">
                <button type="button" onClick={() => setModalOpen(false)} className="rounded-lg border border-[#354338] px-4 py-3 text-sm">Cancelar</button>
                <button type="submit" disabled={saving} className="rounded-lg bg-emerald-500 px-5 py-3 text-sm font-semibold text-[#07120b] disabled:opacity-50">{saving ? "Guardando..." : "Guardar"}</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </AppShell>
  );
}
