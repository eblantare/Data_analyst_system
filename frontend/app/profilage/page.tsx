
"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import type { ElementType } from "react";
import {
  Activity,
  AlertCircle,
  BarChart3,
  CalendarDays,
  CheckCircle2,
  Database,
  FileSpreadsheet,
  Fingerprint,
  Hash,
  Info,
  Loader2,
  RefreshCw,
  Search,
  Table2,
  Type,
  MapPin,
  Filter,
  X,
  ChevronDown,
} from "lucide-react";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

interface VariableProfile {
  name: string;
  dtype: string;
  type: string;
  role?: string;
  description?: string;
  missing: number;
  unique: number;
  min?: number;
  max?: number;
  mean?: number;
  median?: number;
  std?: number;
  min_date?: string;
  max_date?: string;
  unique_dates?: number;
  modalities?: Record<string, number>;
}

interface SheetInfo {
  name: string;
  rows: number;
  columns: number;
}

interface DatasetInfo {
  id: string;
  name: string;
  format?: string;
  rows: number;
  columns_count: number;
  columns?: string[];
  selected_sheet?: string;
  sheets?: SheetInfo[];
  imported_at?: string;
  preview?: Record<string, unknown>[];
}

interface ProfileResponse {
  status: string;
  dataset: DatasetInfo;
  profile: {
    rows: number;
    columns: number;
    missing_values: number;
    duplicates: number;
    variables: VariableProfile[];
    sample_size_warning?: string | null;
    sample_size_level?: string;
  };
}

const formatNumber = (value: number | undefined | null) =>
  value === undefined || value === null || !Number.isFinite(value)
    ? "—"
    : new Intl.NumberFormat("fr-FR", {
        maximumFractionDigits: 2,
      }).format(value);

const normalizeType = (type: string) => {
  const value = (type || "").toLowerCase().trim();

  if (["numérique", "numeric", "numerique", "number"].includes(value))
    return "numérique";

  if (["catégorielle", "categorical", "categorielle"].includes(value))
    return "catégorielle";

  if (["temporelle", "temporal", "date"].includes(value))
    return "temporelle";

  if (["booléen", "boolean", "booleen", "binaire"].includes(value))
    return "booléen";

  if (["identifiant", "identifier", "id"].includes(value))
    return "identifiant";

  if (["géographique", "geographic", "geographique", "géographie"].includes(value))
    return "géographique";

  if (["textuelle", "textual", "texte", "text"].includes(value))
    return "textuelle";

  return "autre";
};

const typeConfig: Record<
  string,
  { label: string; color: string; background: string; description: string }
> = {
  numérique: {
    label: "Numérique",
    color: "bg-blue-500",
    background: "bg-blue-50 text-blue-700",
    description: "Mesure quantitative",
  },
  catégorielle: {
    label: "Catégorielle",
    color: "bg-violet-500",
    background: "bg-violet-50 text-violet-700",
    description: "Modalités qualitatives",
  },
  temporelle: {
    label: "Temporelle",
    color: "bg-amber-500",
    background: "bg-amber-50 text-amber-700",
    description: "Dates et périodes",
  },
  booléen: {
    label: "Booléenne",
    color: "bg-emerald-500",
    background: "bg-emerald-50 text-emerald-700",
    description: "Indicateur binaire",
  },
  identifiant: {
    label: "Identifiant",
    color: "bg-slate-500",
    background: "bg-slate-100 text-slate-700",
    description: "Code ou référence",
  },
  géographique: {
    label: "Géographique",
    color: "bg-cyan-500",
    background: "bg-cyan-50 text-cyan-700",
    description: "Localisation et territoire",
  },
  textuelle: {
    label: "Textuelle",
    color: "bg-orange-500",
    background: "bg-orange-50 text-orange-700",
    description: "Texte libre et commentaires",
  },
  autre: {
    label: "Autre / non classée",
    color: "bg-gray-400",
    background: "bg-gray-100 text-gray-700",
    description: "Type non déterminé",
  },
};

const typeOrder = [
  "numérique",
  "catégorielle",
  "temporelle",
  "booléen",
  "identifiant",
  "géographique",
  "textuelle",
  "autre",
];

function MetricCard({
  title,
  value,
  subtitle,
  icon: Icon,
  accent,
}: {
  title: string;
  value: string;
  subtitle: string;
  icon: ElementType;
  accent: string;
}) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between gap-3">
        <p className="text-sm font-medium text-slate-500">{title}</p>
        <div className={`rounded-xl p-2.5 ${accent}`}>
          <Icon size={19} />
        </div>
      </div>
      <p className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
        {value}
      </p>
      <p className="mt-1 text-xs text-slate-500">{subtitle}</p>
    </div>
  );
}

function TypeCard({
  type,
  count,
  total,
}: {
  type: string;
  count: number;
  total: number;
}) {
  const config = typeConfig[type];
  const percentage = total > 0 ? (count / total) * 100 : 0;

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className={`h-2.5 w-2.5 rounded-full ${config.color}`} />
          <span className="text-sm font-semibold text-slate-700">
            {config.label}
          </span>
        </div>
        <span className="text-sm font-bold text-slate-900">{count}</span>
      </div>

      <div className="mt-3 h-2 overflow-hidden rounded-full bg-slate-100">
        <div
          className={`h-full rounded-full ${config.color}`}
          style={{ width: `${percentage}%` }}
        />
      </div>

      <div className="mt-2 flex items-center justify-between gap-2">
        <p className="text-xs text-slate-500">{config.description}</p>
        <p className="text-xs font-semibold text-slate-600">
          {formatNumber(percentage)} %
        </p>
      </div>
    </div>
  );
}

function InformationCell({ variable }: { variable: VariableProfile }) {
  const type = normalizeType(variable.type);

  if (type === "numérique") {
    return (
      <div className="space-y-1 text-xs text-slate-600">
        <p>
          Moyenne : <strong>{formatNumber(variable.mean)}</strong>
        </p>
        <p>
          Médiane : <strong>{formatNumber(variable.median)}</strong>
        </p>
        <p>
          Min. : {formatNumber(variable.min)} · Max. :{" "}
          {formatNumber(variable.max)}
        </p>
      </div>
    );
  }

  if (type === "temporelle") {
    return (
      <div className="text-xs text-slate-600">
        <p>{variable.min_date || "Date minimale inconnue"}</p>
        <p className="my-1 text-slate-400">jusqu'à</p>
        <p>{variable.max_date || "Date maximale inconnue"}</p>
      </div>
    );
  }

  if (type === "catégorielle") {
    const modalities = Object.entries(variable.modalities || {});
    const topModalities = modalities
      .sort((a, b) => b[1] - a[1])
      .slice(0, 3);

    return (
      <div className="space-y-1 text-xs text-slate-600">
        <p>
          <strong>{modalities.length}</strong> modalité(s)
        </p>
        {topModalities.map(([name, count]) => (
          <p key={name} className="truncate" title={name}>
            {name} : {formatNumber(count)}
          </p>
        ))}
      </div>
    );
  }

  if (type === "géographique") {
    return (
      <span className="inline-flex items-center gap-1 text-xs text-cyan-700">
        <MapPin size={14} />
        Variable de localisation
      </span>
    );
  }

  if (type === "textuelle") {
    return (
      <span className="inline-flex items-center gap-1 text-xs text-orange-700">
        <Type size={14} />
        Texte et contenu libre
      </span>
    );
  }

  if (type === "identifiant") {
    return (
      <span className="inline-flex items-center gap-1 text-xs text-slate-600">
        <Fingerprint size={14} />
        Référence d'identification
      </span>
    );
  }

  if (type === "booléen") {
    return <span className="text-xs text-emerald-700">Variable binaire</span>;
  }

  return <span className="text-xs text-slate-400">Aucune information</span>;
}

export default function ProfilagePage() {
  const [result, setResult] = useState<ProfileResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("tous");
  const [missingOnly, setMissingOnly] = useState(false);
  const [sortBy, setSortBy] = useState("name");

  const loadProfile = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${API_URL}/api/dataset/profile`, {
        cache: "no-store",
      });

      const body = await response.json();

      if (!response.ok) {
        throw new Error(
          body.detail || "Impossible de récupérer le profil des données."
        );
      }

      if (!body.profile || !Array.isArray(body.profile.variables)) {
        throw new Error("La réponse du serveur ne contient pas de profil exploitable.");
      }

      setResult(body);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Erreur de communication avec le serveur Python."
      );
      setResult(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadProfile();
  }, [loadProfile]);

  const variables = result?.profile.variables ?? [];

  const normalizedVariables = useMemo(
    () =>
      variables.map((variable) => ({
        ...variable,
        normalizedType: normalizeType(variable.type),
      })),
    [variables]
  );

  const typeCounts = useMemo(() => {
    const counts: Record<string, number> = {};

    typeOrder.forEach((type) => {
      counts[type] = 0;
    });

    normalizedVariables.forEach((variable) => {
      counts[variable.normalizedType] =
        (counts[variable.normalizedType] || 0) + 1;
    });

    return counts;
  }, [normalizedVariables]);

  const filteredVariables = useMemo(() => {
    let filtered = normalizedVariables.filter((variable) => {
      const matchesSearch = variable.name
        .toLowerCase()
        .includes(search.toLowerCase().trim());

      const matchesType =
        typeFilter === "tous" || variable.normalizedType === typeFilter;

      const matchesMissing = !missingOnly || variable.missing > 0;

      return matchesSearch && matchesType && matchesMissing;
    });

    if (sortBy === "missing") {
      filtered = [...filtered].sort((a, b) => b.missing - a.missing);
    } else if (sortBy === "unique") {
      filtered = [...filtered].sort((a, b) => b.unique - a.unique);
    } else {
      filtered = [...filtered].sort((a, b) =>
        a.name.localeCompare(b.name, "fr")
      );
    }

    return filtered;
  }, [normalizedVariables, search, typeFilter, missingOnly, sortBy]);

  const totalVariables = variables.length;
  const rows = result?.profile.rows ?? 0;
  const missingValues = result?.profile.missing_values ?? 0;
  const duplicates = result?.profile.duplicates ?? 0;

  const missingPercentage =
    rows > 0 && result?.profile.columns
      ? (missingValues / (rows * result.profile.columns)) * 100
      : 0;

  const resetFilters = () => {
    setSearch("");
    setTypeFilter("tous");
    setMissingOnly(false);
    setSortBy("name");
  };

  return (
    <main className="min-h-screen bg-slate-50 p-4 sm:p-6 lg:p-8">
      <div className="mx-auto max-w-7xl space-y-7">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
          <div>
            <div className="mb-2 flex items-center gap-2 text-sm text-slate-500">
              <Database size={16} />
              <span>Analyse des données</span>
              <span>/</span>
              <span className="font-medium text-slate-700">Profilage</span>
            </div>

            <h1 className="text-2xl font-bold tracking-tight text-slate-900 md:text-3xl">
              Profilage des données
            </h1>

            <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-500">
              Explorez la structure du jeu de données, les types de variables
              et les principaux indicateurs de qualité.
            </p>
          </div>

          <button
            onClick={loadProfile}
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-700 disabled:opacity-50"
          >
            <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
            Actualiser
          </button>
        </div>

        {loading && (
          <div className="flex min-h-72 flex-col items-center justify-center rounded-2xl border border-slate-200 bg-white">
            <Loader2 className="animate-spin text-blue-600" size={36} />
            <p className="mt-4 font-semibold text-slate-700">
              Analyse du jeu de données...
            </p>
            <p className="mt-1 text-sm text-slate-500">
              Le moteur Python calcule le profil des variables.
            </p>
          </div>
        )}

        {!loading && error && (
          <div className="rounded-2xl border border-red-200 bg-red-50 p-6">
            <div className="flex items-start gap-3">
              <AlertCircle className="mt-0.5 text-red-600" size={22} />
              <div>
                <h2 className="font-semibold text-red-800">
                  Impossible de charger le profilage
                </h2>
                <p className="mt-1 text-sm text-red-700">{error}</p>
                <button
                  onClick={loadProfile}
                  className="mt-4 rounded-lg bg-red-700 px-4 py-2 text-sm font-semibold text-white hover:bg-red-800"
                >
                  Réessayer
                </button>
              </div>
            </div>
          </div>
        )}

        {!loading && result && (
          <>
            {result.profile.sample_size_warning && (
              <section
                className={`rounded-2xl border p-5 ${
                  result.profile.sample_size_level === "critique"
                    ? "border-red-200 bg-red-50"
                    : result.profile.sample_size_level === "faible"
                      ? "border-amber-200 bg-amber-50"
                      : "border-blue-200 bg-blue-50"
                }`}
              >
                <div className="flex items-start gap-3">
                  <AlertCircle
                    size={22}
                    className={`mt-0.5 shrink-0 ${
                      result.profile.sample_size_level === "critique"
                        ? "text-red-600"
                        : result.profile.sample_size_level === "faible"
                          ? "text-amber-600"
                          : "text-blue-600"
                    }`}
                  />
                  <div>
                    <h2 className="font-semibold text-slate-800">
                      Attention : taille de l'échantillon
                    </h2>
                    <p className="mt-1 text-sm leading-6 text-slate-700">
                      {result.profile.sample_size_warning}
                    </p>
                    <p className="mt-2 text-xs font-medium text-slate-600">
                      Observations disponibles : {formatNumber(rows)}
                    </p>
                  </div>
                </div>
              </section>
            )}

            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
                <div className="flex items-center gap-3">
                  <div className="rounded-xl bg-emerald-50 p-3">
                    <FileSpreadsheet className="text-emerald-700" size={24} />
                  </div>
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                      Jeu de données actif
                    </p>
                    <h2 className="mt-1 font-semibold text-slate-900">
                      {result.dataset.name}
                    </h2>
                    {result.dataset.selected_sheet && (
                      <p className="mt-1 text-sm text-slate-500">
                        Feuillet :{" "}
                        <span className="font-semibold text-slate-700">
                          {result.dataset.selected_sheet}
                        </span>
                      </p>
                    )}
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-3">
                  {result.dataset.format && (
                    <span className="rounded-lg bg-slate-100 px-3 py-2 text-xs font-semibold uppercase text-slate-600">
                      {result.dataset.format}
                    </span>
                  )}
                  <span className="inline-flex items-center gap-2 text-sm font-medium text-emerald-700">
                    <CheckCircle2 size={17} />
                    Profilage effectué
                  </span>
                </div>
              </div>

              <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-3">
                {[
                  { label: "Lignes", value: result.dataset.rows },
                  { label: "Colonnes", value: result.dataset.columns_count },
                  {
                    label: "Dimensions",
                    value: `${formatNumber(result.dataset.rows)} × ${formatNumber(result.dataset.columns_count)}`,
                  },
                ].map((item) => (
                  <div
                    key={item.label}
                    className="rounded-xl border border-slate-100 bg-slate-50 p-4"
                  >
                    <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                      {item.label}
                    </p>
                    <p className="mt-1 text-xl font-bold text-slate-900">
                      {typeof item.value === "number"
                        ? formatNumber(item.value)
                        : item.value}
                    </p>
                  </div>
                ))}
              </div>
            </section>

            <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <MetricCard
                title="Observations"
                value={formatNumber(rows)}
                subtitle="Nombre total de lignes"
                icon={Table2}
                accent="bg-blue-50 text-blue-700"
              />
              <MetricCard
                title="Variables"
                value={formatNumber(result.profile.columns)}
                subtitle="Nombre total de colonnes"
                icon={Hash}
                accent="bg-violet-50 text-violet-700"
              />
              <MetricCard
                title="Valeurs manquantes"
                value={formatNumber(missingValues)}
                subtitle={`${formatNumber(missingPercentage)} % des cellules`}
                icon={AlertCircle}
                accent="bg-amber-50 text-amber-700"
              />
              <MetricCard
                title="Doublons"
                value={formatNumber(duplicates)}
                subtitle="Lignes dupliquées"
                icon={Activity}
                accent="bg-rose-50 text-rose-700"
              />
            </section>

            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="mb-5 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex items-center gap-2">
                  <BarChart3 size={20} className="text-slate-600" />
                  <h2 className="font-semibold text-slate-900">
                    Répartition des types de variables
                  </h2>
                </div>
                <span className="text-sm text-slate-500">
                  {totalVariables} variables analysées
                </span>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
                {typeOrder.map((type) => (
                  <TypeCard
                    key={type}
                    type={type}
                    count={typeCounts[type] || 0}
                    total={totalVariables}
                  />
                ))}
              </div>

              <div className="mt-5 flex items-start gap-2 rounded-xl bg-blue-50 p-4">
                <Info
                  size={18}
                  className="mt-0.5 shrink-0 text-blue-600"
                />
                <p className="text-sm leading-6 text-blue-800">
                  Les variables géographiques décrivent les localisations.
                  Les variables textuelles contiennent des commentaires ou
                  des descriptions. Les identifiants servent à reconnaître
                  les enregistrements et ne doivent pas être traités comme
                  des mesures quantitatives.
                </p>
              </div>
            </section>

            <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
              <div className="border-b border-slate-100 p-5">
                <div className="flex flex-col gap-2 lg:flex-row lg:items-center lg:justify-between">
                  <div>
                    <h2 className="font-semibold text-slate-900">
                      Détail des variables
                    </h2>
                    <p className="mt-1 text-sm text-slate-500">
                      Explorez les caractéristiques de chaque colonne du
                      feuillet actif.
                    </p>
                  </div>
                  <span className="text-sm font-medium text-slate-500">
                    {filteredVariables.length} résultat(s)
                  </span>
                </div>

                <div className="mt-5 grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-4">
                  <div className="relative">
                    <Search
                      size={17}
                      className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                    />
                    <input
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                      placeholder="Rechercher une variable..."
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2.5 pl-10 pr-3 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                    />
                  </div>

                  <div className="relative">
                    <Filter
                      size={16}
                      className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                    />
                    <select
                      value={typeFilter}
                      onChange={(e) => setTypeFilter(e.target.value)}
                      className="w-full appearance-none rounded-xl border border-slate-200 bg-slate-50 py-2.5 pl-10 pr-9 text-sm outline-none focus:border-blue-500"
                    >
                      <option value="tous">Tous les types</option>
                      {typeOrder.map((type) => (
                        <option key={type} value={type}>
                          {typeConfig[type].label}
                        </option>
                      ))}
                    </select>
                    <ChevronDown
                      size={15}
                      className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400"
                    />
                  </div>

                  <div className="relative">
                    <select
                      value={sortBy}
                      onChange={(e) => setSortBy(e.target.value)}
                      className="w-full appearance-none rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 pr-9 text-sm outline-none focus:border-blue-500"
                    >
                      <option value="name">Tri : nom de variable</option>
                      <option value="missing">Tri : valeurs manquantes</option>
                      <option value="unique">Tri : valeurs uniques</option>
                    </select>
                    <ChevronDown
                      size={15}
                      className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400"
                    />
                  </div>

                  <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-700">
                    <input
                      type="checkbox"
                      checked={missingOnly}
                      onChange={(e) => setMissingOnly(e.target.checked)}
                      className="h-4 w-4 rounded border-slate-300 accent-blue-600"
                    />
                    Avec valeurs manquantes uniquement
                  </label>
                </div>

                {(search || typeFilter !== "tous" || missingOnly || sortBy !== "name") && (
                  <button
                    onClick={resetFilters}
                    className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-blue-700 hover:text-blue-900"
                  >
                    <X size={14} />
                    Réinitialiser les filtres
                  </button>
                )}
              </div>

              <div className="overflow-x-auto">
                <table className="w-full min-w-[950px] text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="px-5 py-4">Variable</th>
                      <th className="px-5 py-4">Type logique</th>
                      <th className="px-5 py-4">Type pandas</th>
                      <th className="px-5 py-4 text-right">Valeurs uniques</th>
                      <th className="px-5 py-4 text-right">Manquantes</th>
                      <th className="px-5 py-4">Informations</th>
                    </tr>
                  </thead>

                  <tbody className="divide-y divide-slate-100">
                    {filteredVariables.map((variable) => {
                      const config = typeConfig[variable.normalizedType];

                      return (
                        <tr
                          key={variable.name}
                          className="transition hover:bg-slate-50"
                        >
                          <td className="max-w-[280px] px-5 py-4">
                            <p
                              className="font-semibold text-slate-800"
                              title={variable.name}
                            >
                              {variable.name}
                            </p>
                            {variable.role && (
                              <p className="mt-1 text-xs text-slate-400">
                                Rôle : {variable.role}
                              </p>
                            )}
                            {variable.description && (
                              <p
                                className="mt-1 line-clamp-2 text-xs text-slate-500"
                                title={variable.description}
                              >
                                {variable.description}
                              </p>
                            )}
                          </td>

                          <td className="px-5 py-4">
                            <span
                              className={`inline-flex rounded-full px-3 py-1 text-xs font-semibold ${config.background}`}
                            >
                              {config.label}
                            </span>
                          </td>

                          <td className="px-5 py-4 text-slate-500">
                            {variable.dtype || "—"}
                          </td>

                          <td className="px-5 py-4 text-right font-medium text-slate-700">
                            {formatNumber(variable.unique)}
                          </td>

                          <td className="px-5 py-4 text-right">
                            <span
                              className={
                                variable.missing > 0
                                  ? "font-semibold text-amber-600"
                                  : "font-semibold text-emerald-600"
                              }
                            >
                              {formatNumber(variable.missing)}
                            </span>
                          </td>

                          <td className="px-5 py-4">
                            <InformationCell variable={variable} />
                          </td>
                        </tr>
                      );
                    })}

                    {filteredVariables.length === 0 && (
                      <tr>
                        <td
                          colSpan={6}
                          className="px-5 py-12 text-center"
                        >
                          <Search
                            size={26}
                            className="mx-auto text-slate-300"
                          />
                          <p className="mt-3 font-medium text-slate-600">
                            Aucune variable trouvée
                          </p>
                          <p className="mt-1 text-sm text-slate-400">
                            Modifiez votre recherche ou vos filtres.
                          </p>
                          <button
                            onClick={resetFilters}
                            className="mt-3 text-sm font-semibold text-blue-700 hover:underline"
                          >
                            Réinitialiser les filtres
                          </button>
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>

              <div className="border-t border-slate-100 px-5 py-3 text-xs text-slate-500">
                {filteredVariables.length} variable(s) affichée(s) sur{" "}
                {variables.length}.
              </div>
            </section>

            <section className="space-y-4">
              <div>
                <h2 className="text-lg font-bold text-slate-900">
                  Statistiques détaillées
                </h2>
                <p className="mt-1 text-sm text-slate-500">
                  Indicateurs descriptifs des variables numériques.
                </p>
              </div>

              {typeCounts["numérique"] === 0 ? (
                <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
                  Aucune variable numérique à présenter.
                </div>
              ) : (
                <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                  {normalizedVariables
                    .filter((v) => v.normalizedType === "numérique")
                    .map((variable) => (
                      <div
                        key={variable.name}
                        className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
                      >
                        <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
                          <Hash size={18} className="text-blue-600" />
                          <h3 className="font-semibold text-slate-900">
                            {variable.name}
                          </h3>
                        </div>

                        <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-3">
                          {[
                            ["Minimum", variable.min],
                            ["Maximum", variable.max],
                            ["Moyenne", variable.mean],
                            ["Médiane", variable.median],
                            ["Écart-type", variable.std],
                            ["Valeurs uniques", variable.unique],
                          ].map(([label, value]) => (
                            <div key={String(label)}>
                              <p className="text-xs text-slate-500">
                                {String(label)}
                              </p>
                              <p className="mt-1 font-semibold text-slate-900">
                                {formatNumber(
                                  typeof value === "number" ? value : undefined
                                )}
                              </p>
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                </div>
              )}
            </section>

            <div className="flex items-start gap-3 rounded-xl border border-blue-100 bg-blue-50 p-4">
              <CalendarDays
                className="mt-0.5 shrink-0 text-blue-600"
                size={19}
              />
              <p className="text-sm leading-6 text-blue-800">
                Ce diagnostic est calculé à partir du fichier et du feuillet
                actuellement sélectionnés. Le profilage décrit la structure
                des données ; il ne constitue pas à lui seul une validation
                de leur qualité métier. Les types de variables permettent
                d'orienter les analyses statistiques adaptées.
              </p>
            </div>
          </>
        )}
      </div>
    </main>
  );
}
