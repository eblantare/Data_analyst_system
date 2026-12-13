
"use client";

import { usePathname } from "next/navigation";

const pageInfo: Record<
  string,
  { title: string; subtitle: string }
> = {
  "/": {
    title: "Tableau de bord",
    subtitle: "Vue générale de votre environnement analytique",
  },
  "/importer": {
    title: "Importer des données",
    subtitle: "Importez vos fichiers pour démarrer une analyse",
  },
  "/donnees": {
    title: "Consulter les données",
    subtitle: "Explorez et consultez votre jeu de données",
  },
  "/nettoyage": {
    title: "Nettoyage",
    subtitle: "Préparez et améliorez la qualité de vos données",
  },
  "/profilage": {
    title: "Profilage",
    subtitle: "Évaluez la structure et la qualité des données",
  },
  "/statistiques": {
    title: "Statistiques",
    subtitle: "Explorez les indicateurs statistiques",
  },
  "/croisees": {
    title: "Analyses croisées",
    subtitle: "Étudiez les relations entre vos variables",
  },
  "/temporel": {
    title: "Analyse temporelle",
    subtitle: "Explorez les évolutions dans le temps",
  },
  "/correlations": {
    title: "Corrélations",
    subtitle: "Analysez les liens entre variables numériques",
  },
  "/graphiques": {
    title: "Graphiques",
    subtitle: "Visualisez vos données et vos résultats",
  },
  "/interpretations": {
    title: "Interprétations",
    subtitle: "Comprenez les résultats de vos analyses",
  },
  "/rapports": {
    title: "Rapports",
    subtitle: "Générez et exportez vos rapports d'analyse",
  },
};

export default function Header() {
  const pathname = usePathname();

  const currentPage = pageInfo[pathname] ?? {
    title: "Data Analytics Engine",
    subtitle: "Plateforme d'analyse et de visualisation de données",
  };

  return (
    <header className="sticky top-0 z-30 flex min-h-20 items-center justify-between border-b border-slate-200 bg-white/95 px-4 py-3 backdrop-blur sm:px-6 lg:px-8">
      <div className="min-w-0 pl-12 sm:pl-0">
        <h1 className="truncate text-lg font-bold tracking-tight text-slate-900 sm:text-xl">
          {currentPage.title}
        </h1>

        <p className="mt-1 hidden text-xs text-slate-500 sm:block sm:text-sm">
          {currentPage.subtitle}
        </p>
      </div>

      <div className="hidden shrink-0 items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-600 sm:flex">
        <span className="h-2 w-2 rounded-full bg-blue-600" />
        Data Analytics Engine
      </div>
    </header>
  );
}
