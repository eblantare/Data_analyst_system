
"use client";

import {
  BarChart3,
  Database,
  FileBarChart,
  FileText,
  Gauge,
  Home,
  LineChart,
  Settings,
  Upload,
  Users,
  FileSpreadsheet,
  Menu,
  X,
} from "lucide-react";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

type MenuItem = {
  label: string;
  href: string;
  icon: React.ElementType;
  section?: string;
};

const menuItems: MenuItem[] = [
  {
    label: "Tableau de bord",
    href: "/",
    icon: Home,
  },
  {
    label: "Importer des données",
    href: "/importer",
    icon: Upload,
    section: "DONNÉES",
  },
  {
    label: "Consulter les données",
    href: "/donnees",
    icon: Database,
  },
  {
    label: "Nettoyage",
    href: "/nettoyage",
    icon: Settings,
  },
  {
    label: "Profilage",
    href: "/profilage",
    icon: Gauge,
    section: "ANALYSE",
  },
  {
    label: "Statistiques",
    href: "/statistiques",
    icon: BarChart3,
  },
  {
    label: "Analyses croisées",
    href: "/croisees",
    icon: FileBarChart,
  },
  {
    label: "Analyse temporelle",
    href: "/temporel",
    icon: LineChart,
  },
  {
    label: "Corrélations",
    href: "/correlations",
    icon: Users,
  },
  {
    label: "Graphiques",
    href: "/graphiques",
    icon: BarChart3,
    section: "VISUALISATIONS",
  },
  {
    label: "Interprétations",
    href: "/interpretations",
    icon: FileText,
  },
  {
    label: "Rapports",
    href: "/rapports",
    icon: FileSpreadsheet,
    section: "EXPORTATION",
  },
];

export default function Sidebar() {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <>
      {/* Bouton d'ouverture sur mobile */}
      <button
        type="button"
        onClick={() => setMobileOpen(true)}
        aria-label="Ouvrir le menu"
        aria-expanded={mobileOpen}
        className="fixed left-4 top-4 z-40 flex h-10 w-10 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-700 shadow-sm transition hover:bg-slate-100 lg:hidden"
      >
        <Menu size={21} />
      </button>

      {/* Fond sombre sur mobile */}
      <button
        type="button"
        onClick={() => setMobileOpen(false)}
        aria-label="Fermer le menu"
        tabIndex={mobileOpen ? 0 : -1}
        className={`fixed inset-0 z-40 bg-slate-950/40 transition-opacity duration-300 lg:hidden ${
          mobileOpen
            ? "visible opacity-100"
            : "invisible opacity-0"
        }`}
      />

      {/* Navigation latérale */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-72 flex-col border-r border-slate-200 bg-white transition-transform duration-300 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        } lg:translate-x-0`}
      >
        {/* Identité de l'application */}
        <div className="flex h-20 shrink-0 items-center justify-between border-b border-slate-200 px-5">
          <div className="flex items-center">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-slate-900 text-white">
              <BarChart3 size={21} />
            </div>

            <div className="ml-3">
              <div className="text-sm font-bold tracking-wide text-slate-900">
                DATA ANALYTICS
              </div>

              <div className="text-xs font-medium text-slate-500">
                ENGINE
              </div>
            </div>
          </div>

          {/* Bouton de fermeture mobile */}
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            aria-label="Fermer le menu"
            className="flex h-9 w-9 items-center justify-center rounded-lg text-slate-500 transition hover:bg-slate-100 hover:text-slate-900 lg:hidden"
          >
            <X size={20} />
          </button>
        </div>

        {/* Navigation principale */}
        <nav className="flex-1 overflow-y-auto px-3 py-5">
          {menuItems.map((item) => {
            const Icon = item.icon;

            const isActive =
              item.href === "/"
                ? pathname === "/"
                : pathname === item.href ||
                  pathname.startsWith(`${item.href}/`);

            return (
              <div key={item.href}>
                {item.section && (
                  <div className="mb-2 mt-5 px-3 text-[10px] font-bold tracking-[0.18em] text-slate-400">
                    {item.section}
                  </div>
                )}

                <Link
                  href={item.href}
                  aria-current={isActive ? "page" : undefined}
                  onClick={() => setMobileOpen(false)}
                  className={`mb-1 flex w-full items-center rounded-xl px-3 py-2.5 text-left text-sm transition ${
                    isActive
                      ? "bg-slate-900 font-semibold text-white shadow-sm"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                  }`}
                >
                  <Icon size={18} className="shrink-0" />

                  <span className="ml-3 whitespace-nowrap">
                    {item.label}
                  </span>
                </Link>
              </div>
            );
          })}
        </nav>

        {/* Pied de navigation */}
        <div className="shrink-0 border-t border-slate-200 p-4">
          <div className="rounded-2xl bg-slate-50 p-4">
            <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
              Plateforme
            </div>

            <div className="mt-2 text-sm font-semibold text-slate-800">
              Data Analytics Engine
            </div>

            <div className="mt-2 text-xs text-slate-500">
              Analyse et visualisation de données
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}
