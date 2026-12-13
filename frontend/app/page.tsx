
"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  BarChart3,
  Database,
  FileSpreadsheet,
  FileText,
  Gauge,
  Layers3,
  RefreshCw,
  Rows3,
  Columns3,
  AlertCircle,
  CheckCircle2,
  ArrowRight,
  Upload,
  ChartNoAxesCombined,
} from "lucide-react";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

type DataObject = Record<string, unknown>;

type DashboardData = {
  dataset: DataObject | null;
  profile: DataObject | null;
  statistics: DataObject | null;
};

function asObject(value: unknown): DataObject {
  return value !== null && typeof value === "object"
    ? (value as DataObject)
    : {};
}

function formatNumber(value: unknown): string {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return "—";
  }

  return new Intl.NumberFormat("fr-FR", {
    maximumFractionDigits: 2,
  }).format(value);
}

function findNumber(
  object: unknown,
  possibleKeys: string[],
  depth = 0
): number | null {
  if (depth > 5 || !object || typeof object !== "object") {
    return null;
  }

  const record = object as DataObject;

  for (const key of possibleKeys) {
    const value = record[key];

    if (typeof value === "number" && Number.isFinite(value)) {
      return value;
    }
  }

  for (const value of Object.values(record)) {
    const result = findNumber(value, possibleKeys, depth + 1);

    if (result !== null) return result;
  }

  return null;
}

function getNumericVariables(statistics: DataObject | null) {
  if (!statistics) {
    return { variables: [], total: 0 };
  }

  const numeric = asObject(statistics.numeric);

  const allVariables = Object.entries(numeric)
    .filter(([, value]) => value && typeof value === "object")
    .map(([name, value]) => {
      const details = asObject(value);

      return {
        name,
        mean: details.mean,
        count: details.count,
        sum: details.sum,
      };
    });

  return {
    variables: allVariables.slice(0, 5),
    total: allVariables.length,
  };
}

export default function HomePage() {
  const [data, setData] = useState<DashboardData>({
    dataset: null,
    profile: null,
    statistics: null,
  });

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [hasDataset, setHasDataset] = useState(false);

  async function loadDashboard() {
    setLoading(true);
    setError("");

    try {
      const activeResponse = await fetch(
        `${API_URL}/api/dataset/active`,
        { cache: "no-store" }
      );

      if (!activeResponse.ok) {
        throw new Error("Impossible de récupérer le jeu de données.");
      }

      const activeResult = await activeResponse.json();

      if (
        activeResult.active === false ||
        activeResult.status !== "success"
      ) {
        setHasDataset(false);
        setData({
          dataset: null,
          profile: null,
          statistics: null,
        });
        return;
      }

      const dataset = asObject(activeResult.dataset);

      setHasDataset(true);

      const [profileResponse, statisticsResponse] =
        await Promise.all([
          fetch(`${API_URL}/api/dataset/profile`, {
            cache: "no-store",
          }),
          fetch(`${API_URL}/api/dataset/statistics`, {
            cache: "no-store",
          }),
        ]);

      if (!profileResponse.ok || !statisticsResponse.ok) {
        throw new Error(
          "Le jeu de données est chargé, mais les analyses ne sont pas disponibles."
        );
      }

      const profileResult = await profileResponse.json();
      const statisticsResult = await statisticsResponse.json();

      setData({
        dataset,
        profile: asObject(profileResult.profile),
        statistics: asObject(statisticsResult.statistics),
      });
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Une erreur est survenue."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  const dataset = data.dataset;
  const profile = data.profile;
  const statistics = data.statistics;

  const rows =
    typeof dataset?.rows === "number" ? dataset.rows : null;

  const columns =
    typeof dataset?.columns_count === "number"
      ? dataset.columns_count
      : Array.isArray(dataset?.columns)
        ? dataset.columns.length
        : null;

  const missing = findNumber(profile, [
    "missing_values",
    "missing_count",
    "total_missing",
    "valeurs_manquantes",
    "nombre_valeurs_manquantes",
  ]);

  const duplicates = findNumber(profile, [
    "duplicate_rows",
    "duplicates",
    "duplicate_count",
    "doublons",
    "nombre_doublons",
  ]);

  const numericResult = getNumericVariables(statistics);
  const numericVariables = numericResult.variables;

  return (
    <div className="space-y-7">

      {/* En-tête du tableau de bord */}
      <section className="flex flex-col justify-between gap-5 lg:flex-row lg:items-center">
        <div>
          <div className="mb-2 flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-blue-600" />
            <span className="text-xs font-bold uppercase tracking-[0.18em] text-blue-700">
              Vue générale
            </span>
          </div>

          <h2 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Tableau de bord analytique
          </h2>

          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-500">
            Suivez l'état de vos données, consultez les indicateurs
            et accédez aux différents modules d'analyse.
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={loadDashboard}
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw
              size={16}
              className={loading ? "animate-spin" : ""}
            />
            Actualiser
          </button>

          <Link
            href="/importer"
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-slate-800"
          >
            <Upload size={16} />
            Importer des données
          </Link>
        </div>
      </section>

      {/* Chargement */}
      {loading && (
        <section className="rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-sm">
          <RefreshCw
            size={28}
            className="mx-auto animate-spin text-blue-600"
          />
          <p className="mt-4 text-sm font-medium text-slate-600">
            Chargement du tableau de bord...
          </p>
        </section>
      )}

      {/* Erreur */}
      {!loading && error && (
        <section className="flex items-start gap-3 rounded-2xl border border-red-200 bg-red-50 p-5">
          <AlertCircle className="mt-0.5 shrink-0 text-red-600" size={20} />
          <div>
            <h3 className="text-sm font-bold text-red-800">
              Impossible de charger le tableau de bord
            </h3>
            <p className="mt-1 text-sm text-red-700">{error}</p>
            <button
              type="button"
              onClick={loadDashboard}
              className="mt-3 text-sm font-semibold text-red-800 underline"
            >
              Réessayer
            </button>
          </div>
        </section>
      )}

      {/* Aucun jeu de données */}
      {!loading && !error && !hasDataset && (
        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          <div className="flex flex-col items-center px-6 py-14 text-center">
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
              <Database size={30} />
            </div>

            <h3 className="mt-5 text-xl font-bold text-slate-900">
              Aucun jeu de données actif
            </h3>

            <p className="mt-2 max-w-lg text-sm leading-6 text-slate-500">
              Importez un fichier pour commencer le profilage,
              les analyses statistiques, les visualisations
              et la génération de rapports.
            </p>

            <Link
              href="/importer"
              className="mt-6 inline-flex items-center gap-2 rounded-xl bg-blue-700 px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-800"
            >
              <Upload size={17} />
              Importer un fichier
              <ArrowRight size={16} />
            </Link>
          </div>

          <div className="grid border-t border-slate-100 bg-slate-50 sm:grid-cols-3">
            <EmptyFeature
              icon={<Gauge size={19} />}
              label="Profilage"
            />
            <EmptyFeature
              icon={<BarChart3 size={19} />}
              label="Statistiques"
            />
            <EmptyFeature
              icon={<FileSpreadsheet size={19} />}
              label="Rapports"
            />
          </div>
        </section>
      )}

      {/* Tableau de bord avec données */}
      {!loading && !error && hasDataset && (
        <>
          {/* Cartes KPI */}
          <section>
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-800">
                Indicateurs principaux
              </h3>

              <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">
                <CheckCircle2 size={13} />
                Jeu de données actif
              </span>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <KpiCard
                label="Observations"
                value={formatNumber(rows)}
                description="Nombre de lignes"
                icon={<Rows3 size={20} />}
                color="blue"
              />

              <KpiCard
                label="Variables"
                value={formatNumber(columns)}
                description="Nombre de colonnes"
                icon={<Columns3 size={20} />}
                color="violet"
              />

              <KpiCard
                label="Valeurs manquantes"
                value={missing === null ? "—" : formatNumber(missing)}
                description={
                  missing === null
                    ? "Information non disponible"
                    : "Valeurs détectées"
                }
                icon={<AlertCircle size={20} />}
                color="amber"
              />

              <KpiCard
                label="Doublons"
                value={
                  duplicates === null ? "—" : formatNumber(duplicates)
                }
                description={
                  duplicates === null
                    ? "Information non disponible"
                    : "Lignes dupliquées"
                }
                icon={<Layers3 size={20} />}
                color="emerald"
              />
            </div>
          </section>

          {/* Statistiques et état de l'analyse */}
          <section className="grid gap-6 xl:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6 xl:col-span-2">
              <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
                <div>
                  <h3 className="text-base font-bold text-slate-900">
                    Principales statistiques numériques
                  </h3>
                  <p className="mt-1 text-xs text-slate-500">
                    Moyennes des variables numériques disponibles
                  </p>
                </div>

                <Link
                  href="/statistiques"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-blue-700 hover:text-blue-900"
                >
                  Voir les statistiques
                  <ArrowRight size={14} />
                </Link>
              </div>

              {numericVariables.length > 0 ? (
                <div className="mt-6 divide-y divide-slate-100">
                  {numericVariables.map((variable) => (
                    <div
                      key={variable.name}
                      className="flex items-center justify-between gap-4 py-4 first:pt-0 last:pb-0"
                    >
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold text-slate-700">
                          {variable.name}
                        </p>
                        <p className="mt-1 text-xs text-slate-400">
                          Effectif : {formatNumber(variable.count)}
                        </p>
                      </div>

                      <div className="shrink-0 text-right">
                        <p className="text-lg font-bold tabular-nums text-slate-900">
                          {formatNumber(variable.mean)}
                        </p>
                        <p className="text-[10px] uppercase tracking-wide text-slate-400">
                          Moyenne
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="py-10 text-center">
                  <BarChart3
                    size={30}
                    className="mx-auto text-slate-300"
                  />
                  <p className="mt-3 text-sm text-slate-500">
                    Aucune statistique numérique disponible.
                  </p>
                </div>
              )}

              {numericResult.total > 5 && (
                <p className="mt-5 border-t border-slate-100 pt-4 text-xs text-slate-500">
                  Affichage de 5 variables sur {numericResult.total}.
                </p>
              )}
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
                  <Activity size={20} />
                </div>

                <div>
                  <h3 className="text-base font-bold text-slate-900">
                    État de l'analyse
                  </h3>
                  <p className="text-xs text-slate-500">
                    Disponibilité des résultats
                  </p>
                </div>
              </div>

              <div className="mt-6 space-y-5">
                <SummaryItem
                  title="Observations"
                  value={formatNumber(rows)}
                />

                <SummaryItem
                  title="Variables"
                  value={formatNumber(columns)}
                />

                <SummaryItem
                  title="Variables numériques"
                  value={formatNumber(numericResult.total)}
                />

                <SummaryItem
                  title="Profilage"
                  value={profile ? "Disponible" : "Non disponible"}
                />

                <SummaryItem
                  title="Statistiques"
                  value={statistics ? "Disponibles" : "Non disponibles"}
                />
              </div>
            </div>
          </section>

          {/* Qualité et accès rapide */}
          <section className="grid gap-6 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-50 text-amber-700">
                  <Gauge size={20} />
                </div>

                <div>
                  <h3 className="text-base font-bold text-slate-900">
                    Qualité des données
                  </h3>
                  <p className="text-xs text-slate-500">
                    Informations issues du profilage
                  </p>
                </div>
              </div>

              <div className="mt-6 space-y-3">
                <QualityRow
                  label="Valeurs manquantes"
                  value={
                    missing === null
                      ? "Non disponible"
                      : formatNumber(missing)
                  }
                />

                <QualityRow
                  label="Doublons"
                  value={
                    duplicates === null
                      ? "Non disponible"
                      : formatNumber(duplicates)
                  }
                />

                <QualityRow
                  label="Profilage"
                  value={profile ? "Disponible" : "En attente"}
                  positive={!!profile}
                />

                <QualityRow
                  label="Statistiques"
                  value={statistics ? "Disponibles" : "En attente"}
                  positive={!!statistics}
                />
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-50 text-violet-700">
                  <ChartNoAxesCombined size={20} />
                </div>

                <div>
                  <h3 className="text-base font-bold text-slate-900">
                    Accès rapide
                  </h3>
                  <p className="text-xs text-slate-500">
                    Retrouvez les fonctionnalités principales
                  </p>
                </div>
              </div>

              <div className="mt-5 grid gap-2 sm:grid-cols-2">
                <QuickLink
                  href="/donnees"
                  label="Consulter les données"
                  icon={<Database size={17} />}
                />

                <QuickLink
                  href="/profilage"
                  label="Profilage"
                  icon={<Gauge size={17} />}
                />

                <QuickLink
                  href="/statistiques"
                  label="Statistiques"
                  icon={<BarChart3 size={17} />}
                />

                <QuickLink
                  href="/croisees"
                  label="Analyses croisées"
                  icon={<Layers3 size={17} />}
                />

                <QuickLink
                  href="/graphiques"
                  label="Graphiques"
                  icon={<ChartNoAxesCombined size={17} />}
                />

                <QuickLink
                  href="/rapports"
                  label="Rapports"
                  icon={<FileText size={17} />}
                />
              </div>
            </div>
          </section>
        </>
      )}
    </div>
  );
}

function KpiCard({
  label,
  value,
  description,
  icon,
  color,
}: {
  label: string;
  value: string;
  description: string;
  icon: React.ReactNode;
  color: "blue" | "violet" | "amber" | "emerald";
}) {
  const colors = {
    blue: "bg-blue-50 text-blue-700",
    violet: "bg-violet-50 text-violet-700",
    amber: "bg-amber-50 text-amber-700",
    emerald: "bg-emerald-50 text-emerald-700",
  };

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md">
      <div className="flex items-center justify-between gap-3">
        <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          {label}
        </span>

        <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${colors[color]}`}>
          {icon}
        </div>
      </div>

      <div className="mt-4 text-3xl font-bold tracking-tight text-slate-900">
        {value}
      </div>

      <p className="mt-2 text-xs text-slate-500">
        {description}
      </p>
    </div>
  );
}

function SummaryItem({
  title,
  value,
}: {
  title: string;
  value: string;
}) {
  return (
    <div className="flex items-center justify-between gap-3 border-b border-slate-100 pb-4 last:border-0 last:pb-0">
      <span className="text-xs font-medium text-slate-600">
        {title}
      </span>

      <span className="text-sm font-bold text-slate-900">
        {value}
      </span>
    </div>
  );
}

function QualityRow({
  label,
  value,
  positive,
}: {
  label: string;
  value: string;
  positive?: boolean;
}) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-xl bg-slate-50 px-4 py-3">
      <span className="text-xs font-medium text-slate-600">
        {label}
      </span>

      <span
        className={`text-xs font-bold ${
          positive === undefined
            ? "text-slate-800"
            : positive
              ? "text-emerald-700"
              : "text-amber-700"
        }`}
      >
        {value}
      </span>
    </div>
  );
}

function QuickLink({
  href,
  label,
  icon,
}: {
  href: string;
  label: string;
  icon: React.ReactNode;
}) {
  return (
    <Link
      href={href}
      className="group flex min-w-0 items-center gap-3 rounded-xl border border-slate-200 px-3 py-3 text-xs font-semibold text-slate-700 transition hover:border-blue-300 hover:bg-blue-50 hover:text-blue-800"
    >
      <span className="shrink-0 text-slate-400 transition group-hover:text-blue-700">
        {icon}
      </span>

      <span className="min-w-0 flex-1">{label}</span>

      <ArrowRight
        size={14}
        className="shrink-0 text-slate-300 transition group-hover:translate-x-0.5 group-hover:text-blue-700"
      />
    </Link>
  );
}

function EmptyFeature({
  icon,
  label,
}: {
  icon: React.ReactNode;
  label: string;
}) {
  return (
    <div className="flex items-center justify-center gap-2 border-b border-slate-100 px-4 py-4 text-xs font-semibold text-slate-500 last:border-b-0 sm:border-b-0 sm:border-r sm:last:border-r-0">
      <span className="text-blue-600">{icon}</span>
      {label}
    </div>
  );
}
