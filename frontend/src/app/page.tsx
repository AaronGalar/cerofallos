"use client";

import { useCallback, useEffect, useState } from "react";
import AppShell from "@/components/AppShell";

const API_URL = "http://127.0.0.1:8000";

type Dashboard = {
  projects: number;
  test_cases: number;
  executed: number;
  incidents: number;
  coverage_percentage: number;
  success_percentage: number;
  failure_percentage: number;
  status_counts: Record<string, number>;
  status_percentages: Record<string, number>;
  recent_projects: Array<{
    id: number;
    name: string;
    description: string;
    created_at: string;
  }>;
};

export default function Home() {
  const [data, setData] = useState<Dashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`${API_URL}/api/dashboard`, { cache: "no-store" });
      if (!response.ok) throw new Error("No se pudieron recuperar los datos.");
      setData(await response.json());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error de conexión.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const stats = [
    { label: "Proyectos", value: data?.projects, detail: "Proyectos registrados" },
    { label: "Casos de prueba", value: data?.test_cases, detail: "Casos registrados" },
    { label: "Casos cubiertos", value: data?.executed, detail: "Correctos, fallidos y no aplicables" },
    { label: "Incidencias", value: data?.incidents, detail: "Incidencias detectadas" },
  ];

  return (
    <AppShell breadcrumb="Dashboard">
      <header className="mb-10 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold">Dashboard</h1>
          <p className="mt-2 text-sm text-gray-400">
            Bienvenido a tu centro de gestión de calidad.
          </p>
        </div>
        <button
          onClick={loadDashboard}
          disabled={loading}
          className="rounded-lg border border-[#354338] px-4 py-3 text-sm text-gray-300 hover:bg-[#222b24] disabled:opacity-50"
        >
          ↻ Actualizar
        </button>
      </header>

      {error && (
        <div className="mb-6 rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
          {error}
        </div>
      )}

      <div className="mb-10 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map((stat) => (
          <div key={stat.label} className="rounded-xl border border-[#29372d] bg-[#171e19] p-6">
            <p className="text-sm text-gray-400">{stat.label}</p>
            <p className="mt-4 text-4xl font-bold">{loading ? "—" : stat.value}</p>
            <p className="mt-2 text-xs text-gray-500">{stat.detail}</p>
          </div>
        ))}
      </div>

      <div className="mb-10 grid gap-6 md:grid-cols-3">
        {[
          {
            label: "Cobertura ejecutada",
            value: data?.coverage_percentage ?? 0,
            detail: `${data?.executed ?? 0} de ${data?.test_cases ?? 0} casos`,
            color: "bg-emerald-500",
          },
          {
            label: "Casos correctos",
            value: data?.success_percentage ?? 0,
            detail: `${data?.status_counts?.Correcto ?? 0} casos correctos`,
            color: "bg-blue-500",
          },
          {
            label: "Casos fallidos",
            value: data?.failure_percentage ?? 0,
            detail: `${data?.status_counts?.Fallido ?? 0} incidencias fallidas`,
            color: "bg-red-500",
          },
        ].map((metric) => (
          <div key={metric.label} className="rounded-xl border border-[#29372d] bg-[#171e19] p-6">
            <div className="flex items-end justify-between">
              <p className="text-sm text-gray-400">{metric.label}</p>
              <p className="text-2xl font-bold">{metric.value.toFixed(1)}%</p>
            </div>
            <div className="mt-4 h-2 overflow-hidden rounded-full bg-[#29372d]">
              <div
                className={`h-full rounded-full ${metric.color}`}
                style={{ width: `${Math.min(100, metric.value)}%` }}
              />
            </div>
            <p className="mt-3 text-xs text-gray-500">{metric.detail}</p>
          </div>
        ))}
      </div>

      <section className="mb-10 rounded-xl border border-[#29372d] bg-[#171e19] p-6">
        <div className="mb-5">
          <h2 className="text-lg font-semibold">Estado de los casos</h2>
          <p className="mt-1 text-xs text-gray-500">Pendientes y bloqueados no cuentan como cubiertos.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
          {(["Correcto", "Fallido", "Bloqueado", "Pendiente", "No aplica"] as const).map((status) => {
            const percentage = data?.status_percentages?.[status] ?? 0;
            const colors: Record<string, string> = {
              Correcto: "bg-emerald-500",
              Fallido: "bg-red-500",
              Bloqueado: "bg-orange-500",
              Pendiente: "bg-yellow-500",
              "No aplica": "bg-gray-500",
            };
            return (
              <div key={status}>
                <div className="mb-2 flex justify-between text-sm">
                  <span className="text-gray-400">{status}</span>
                  <span>{data?.status_counts?.[status] ?? 0} · {percentage.toFixed(1)}%</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-[#29372d]">
                  <div className={`h-full rounded-full ${colors[status]}`} style={{ width: `${percentage}%` }} />
                </div>
              </div>
            );
          })}
        </div>
      </section>

      <div className="grid gap-6 xl:grid-cols-3">
        <section className="rounded-xl border border-[#29372d] bg-[#171e19] p-6 xl:col-span-2">
          <div className="mb-6 flex items-center justify-between">
            <div>
              <h2 className="text-lg font-semibold">Proyectos recientes</h2>
              <p className="mt-1 text-xs text-gray-500">Información recuperada de SQLite</p>
            </div>
            <a href="/projects" className="text-sm text-emerald-400 hover:text-emerald-300">
              Ver todos →
            </a>
          </div>

          {loading ? (
            <div className="py-12 text-center text-sm text-gray-400">Cargando proyectos...</div>
          ) : data?.recent_projects.length ? (
            <div className="divide-y divide-[#29372d]">
              {data.recent_projects.map((project) => (
                <div key={project.id} className="flex items-center justify-between gap-4 py-4">
                  <div className="flex min-w-0 items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-500/10 text-emerald-400">▣</div>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-semibold">{project.name}</p>
                      <p className="mt-1 truncate text-xs text-gray-500">{project.description || "Sin descripción"}</p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="py-12 text-center">
              <p className="font-medium">Todavía no tienes proyectos</p>
              <a href="/projects" className="mt-4 inline-block rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-[#07120b]">
                Crear proyecto
              </a>
            </div>
          )}
        </section>

        <section className="rounded-xl border border-[#29372d] bg-[#171e19] p-6">
          <h2 className="mb-6 text-lg font-semibold">Estado del sistema</h2>
          <div className="space-y-5 text-sm">
            <div className="flex justify-between"><span className="text-gray-400">Frontend</span><span className="text-emerald-400">● Online</span></div>
            <div className="flex justify-between"><span className="text-gray-400">Backend</span><span className={error ? "text-red-400" : "text-emerald-400"}>● {error ? "Desconectado" : "Conectado"}</span></div>
            <div className="flex justify-between"><span className="text-gray-400">SQLite</span><span className={error ? "text-gray-500" : "text-emerald-400"}>● {error ? "Sin comprobar" : "Accesible"}</span></div>
          </div>
        </section>
      </div>
    </AppShell>
  );
}
