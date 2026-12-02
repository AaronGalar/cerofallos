"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const navItems = [
  { href: "/", label: "Dashboard", icon: "◫" },
  { href: "/projects", label: "Proyectos", icon: "▣" },
  { href: "/test-cases", label: "Casos de prueba", icon: "☑" },
  { href: "/reports", label: "Informes", icon: "▤" },
  { href: "/backups", label: "Copias", icon: "↺" },
];

export default function AppShell({
  children,
  breadcrumb,
}: {
  children: React.ReactNode;
  breadcrumb: string;
}) {
  const pathname = usePathname();

  return (
    <main className="min-h-screen bg-[#101311] text-[#e8eee9]">
      <div className="flex min-h-screen">
        <aside className="hidden w-64 shrink-0 border-r border-[#29372d] bg-[#151a16] p-6 md:flex md:flex-col">
          <Link href="/" className="mb-10">
            <h1 className="text-2xl font-bold">
              <span className="text-emerald-400">✓</span> CeroFallos
            </h1>
            <p className="mt-1 text-xs tracking-widest text-gray-500">
              QUALITY ASSURANCE
            </p>
          </Link>

          <p className="mb-4 text-xs font-semibold uppercase tracking-wider text-gray-500">
            Workspace
          </p>

          <nav className="space-y-2">
            {navItems.map((item) => {
              const active =
                item.href === "/"
                  ? pathname === "/"
                  : pathname.startsWith(item.href);

              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={
                    active
                      ? "block rounded-lg bg-emerald-500/10 px-4 py-3 text-sm text-emerald-400"
                      : "block rounded-lg px-4 py-3 text-sm text-gray-400 transition hover:bg-[#222b24]"
                  }
                >
                  {item.icon} {item.label}
                </Link>
              );
            })}
          </nav>

          <div className="mt-auto rounded-xl border border-[#29372d] bg-[#1b241d] p-4">
            <p className="text-sm font-semibold">CeroFallos V1.0</p>
            <p className="mt-1 text-xs text-gray-500">Entorno local privado</p>
          </div>
        </aside>

        <section className="min-w-0 flex-1 p-6 md:p-10">
          <div className="mb-8 text-sm text-gray-500">Workspace / {breadcrumb}</div>
          {children}
        </section>
      </div>
    </main>
  );
}
