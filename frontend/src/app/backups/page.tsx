"use client";

import { useEffect, useState } from "react";
import AppShell from "@/components/AppShell";

const API_URL = "http://127.0.0.1:8000";

type Backup = {
  filename: string;
  path: string;
  size: number;
  created_at: string;
};

export default function BackupsPage() {
  const [backups, setBackups] = useState<Backup[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [scheduleEnabled, setScheduleEnabled] = useState(false);
  const [intervalHours, setIntervalHours] = useState(24);

  async function loadBackups() {
    try {
      const response = await fetch(`${API_URL}/api/backups`);
      if (!response.ok) throw new Error("No se pudo consultar el historial.");
      setBackups(await response.json());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error de conexión.");
    }
  }

  useEffect(() => { loadBackups(); }, []);
  useEffect(() => {
    fetch(`${API_URL}/api/backups/schedule`)
      .then((response) => response.json())
      .then((data) => {
        setScheduleEnabled(Boolean(data.enabled));
        setIntervalHours(data.interval_hours || 24);
      })
      .catch(() => undefined);
  }, []);

  async function createBackup() {
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`${API_URL}/api/backups`, { method: "POST" });
      if (!response.ok) throw new Error("No se pudo crear la copia.");
      await loadBackups();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al crear la copia.");
    } finally {
      setLoading(false);
    }
  }

  async function restoreBackup(backup: Backup) {
    if (!window.confirm(`¿Restaurar "${backup.filename}"? Se reemplazarán los datos actuales.`)) return;
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`${API_URL}/api/backups/${encodeURIComponent(backup.filename)}/restore`, { method: "POST" });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "No se pudo restaurar la copia.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al restaurar.");
    } finally {
      setLoading(false);
    }
  }

  async function saveSchedule() {
    setError("");
    try {
      const response = await fetch(
        `${API_URL}/api/backups/schedule?enabled=${scheduleEnabled}&interval_hours=${intervalHours}`,
        { method: "PUT" }
      );
      if (!response.ok) throw new Error("No se pudo guardar la programación.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al guardar la programación.");
    }
  }

  return (
    <AppShell breadcrumb="Copias de seguridad">
      <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold">Copias de seguridad</h1>
          <p className="mt-2 text-sm text-gray-400">Protege la base de datos y las evidencias locales.</p>
        </div>
        <button onClick={createBackup} disabled={loading} className="rounded-lg bg-emerald-500 px-5 py-3 text-sm font-semibold text-[#07120b] disabled:opacity-50">
          {loading ? "Procesando..." : "+ Crear copia"}
        </button>
      </header>

      {error && <div className="mb-6 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">{error}</div>}

      <section className="mb-6 rounded-xl border border-[#29372d] bg-[#171e19] p-6">
        <h2 className="font-semibold">Programación automática</h2>
        <div className="mt-4 flex flex-wrap items-end gap-4">
          <label className="flex items-center gap-2 text-sm text-gray-300">
            <input type="checkbox" checked={scheduleEnabled} onChange={(e) => setScheduleEnabled(e.target.checked)} />
            Crear copias automáticamente
          </label>
          <div>
            <label className="mb-2 block text-xs text-gray-500">Cada cuántas horas</label>
            <input
              type="number"
              min={1}
              value={intervalHours}
              onChange={(e) => setIntervalHours(Number(e.target.value))}
              className="w-32 rounded-lg border border-[#354338] bg-[#101311] px-3 py-2 text-sm"
            />
          </div>
          <button onClick={saveSchedule} className="rounded-lg border border-emerald-500/40 px-4 py-2 text-sm text-emerald-400">
            Guardar programación
          </button>
        </div>
      </section>

      <section className="rounded-xl border border-[#29372d] bg-[#171e19]">
        <div className="border-b border-[#29372d] px-6 py-5"><h2 className="font-semibold">Historial de copias</h2></div>
        {backups.length === 0 ? (
          <div className="p-12 text-center text-sm text-gray-500">Todavía no hay copias de seguridad.</div>
        ) : (
          <div className="divide-y divide-[#29372d]">
            {backups.map((backup) => (
              <article key={backup.filename} className="flex flex-col justify-between gap-4 p-5 sm:flex-row sm:items-center">
                <div>
                  <h3 className="font-semibold">{backup.filename}</h3>
                  <p className="mt-1 text-xs text-gray-500">{new Date(backup.created_at).toLocaleString("es-ES")} · {(backup.size / 1024).toFixed(1)} KB</p>
                </div>
                <button onClick={() => restoreBackup(backup)} disabled={loading} className="rounded-lg border border-amber-500/30 px-4 py-2 text-sm text-amber-400 hover:bg-amber-500/10 disabled:opacity-50">
                  Restaurar
                </button>
              </article>
            ))}
          </div>
        )}
      </section>
    </AppShell>
  );
}
