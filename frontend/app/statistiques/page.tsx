
"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertCircle,
  BarChart3,
  Calculator,
  CheckCircle2,
  Database,
  FileSpreadsheet,
  Hash,
  Layers,
  Loader2,
  RefreshCw,
  Search,
  Table2,
  TrendingUp,
  MapPin,
  FileText,
} from "lucide-react";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

type DataMap = Record<string, any>;

interface DatasetInfo {
  id: string;
  name: string;
  rows: number;
  columns_count: number;
  selected_sheet?: string;
}

interface StatisticsData {
  numeric?: DataMap;
  categorical?: DataMap;
  geographic?: DataMap;
  textual?: DataMap;
  crossed?: DataMap;
  temporal?: DataMap;
  correlations?: DataMap;
}

interface StatisticsResponse {
  status: string;
  dataset: DatasetInfo;
  statistics: StatisticsData;
}

function isObject(value: unknown): value is DataMap {
  return (
    typeof value === "object" &&
    value !== null &&
    !Array.isArray(value)
  );
}

function formatNumber(value: unknown): string {
  if (value === null || value === undefined || value === "") {
    return "—";
  }

  if (typeof value === "number") {
    return new Intl.NumberFormat("fr-FR", {
      maximumFractionDigits: 3,
    }).format(value);
  }

  return String(value);
}

function formatPercentage(value: unknown): string {
  if (typeof value !== "number") return "—";

  return `${new Intl.NumberFormat("fr-FR", {
    maximumFractionDigits: 2,
  }).format(value)} %`;
}

function displayJson(value: unknown): string {
  return JSON.stringify(value, null, 2) ?? "Aucune donnée";
}

function MetricCard({
  title,
  value,
  subtitle,
  icon: Icon,
}: {
  title: string;
  value: string;
  subtitle: string;
  icon: React.ElementType;
}) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between gap-3">
        <p className="text-sm font-medium text-slate-500">{title}</p>
        <div className="rounded-xl bg-slate-100 p-2">
          <Icon size={19} className="text-slate-600" />
        </div>
      </div>

      <p className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
        {value}
      </p>

      <p className="mt-1 text-xs text-slate-500">{subtitle}</p>
    </div>
  );
}

function SectionTitle({
  title,
  description,
  icon: Icon,
}: {
  title: string;
  description: string;
  icon: React.ElementType;
}) {
  return (
    <div className="flex items-start gap-3">
      <div className="rounded-xl bg-blue-50 p-2.5">
        <Icon size={21} className="text-blue-700" />
      </div>
      <div>
        <h2 className="text-lg font-bold text-slate-900">{title}</h2>
        <p className="mt-1 text-sm text-slate-500">{description}</p>
      </div>
    </div>
  );
}

function ExtraAnalysis({
  title,
  description,
  data,
}: {
  title: string;
  description: string;
  data: unknown;
}) {
  const entries = isObject(data) ? Object.entries(data) : [];

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <h3 className="font-semibold text-slate-900">{title}</h3>
      <p className="mt-1 text-sm text-slate-500">{description}</p>

      {entries.length === 0 ? (
        <p className="mt-4 text-sm text-slate-400">
          Aucune donnée disponible pour cette analyse.
        </p>
      ) : (
        <div className="mt-4 space-y-3">
          {entries.map(([key, value]) => (
            <details
              key={key}
              className="overflow-hidden rounded-xl border border-slate-200"
            >
              <summary className="cursor-pointer bg-slate-50 px-4 py-3 text-sm font-medium text-slate-700 hover:bg-slate-100">
                {key}
              </summary>
              <pre className="overflow-x-auto whitespace-pre-wrap break-words border-t border-slate-200 p-4 text-xs leading-5 text-slate-600">
                {displayJson(value)}
              </pre>
            </details>
          ))}
        </div>
      )}
    </section>
  );
}

export default function StatistiquesPage() {
  const [result, setResult] = useState<StatisticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");

  const loadStatistics = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await fetch(
        `${API_URL}/api/dataset/statistics`,
        { cache: "no-store" }
      );

      const body = await response.json();

      if (!response.ok) {
        throw new Error(
          body.detail || "Impossible de récupérer les statistiques."
        );
      }

      if (!body.statistics || !body.dataset) {
        throw new Error("La réponse du serveur est incomplète.");
      }

      setResult(body);
    } catch (err) {
      setResult(null);
      setError(
        err instanceof Error
          ? err.message
          : "Erreur de communication avec le serveur Python."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadStatistics();
  }, [loadStatistics]);

  const statistics = result?.statistics;

  const numeric = statistics?.numeric ?? {};
  const categorical = statistics?.categorical ?? {};

  const numericEntries = useMemo(
    () => Object.entries(numeric),
    [numeric]
  );

  const categoricalEntries = useMemo(
    () => Object.entries(categorical),
    [categorical]
  );

  const filteredNumeric = numericEntries.filter(([name]) =>
    name.toLowerCase().includes(search.toLowerCase())
  );

  const filteredCategorical = categoricalEntries.filter(([name]) =>
    name.toLowerCase().includes(search.toLowerCase())
  );

  const totalVariables =
    numericEntries.length + categoricalEntries.length;

  const totalMissing = [
    ...numericEntries,
    ...categoricalEntries,
  ].reduce((total, [, values]) => {
    const missing = values?.missing;
    return total + (typeof missing === "number" ? missing : 0);
  }, 0);

  return (
    <div className="space-y-7">
      {/* EN-TÊTE */}

      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
        <div>
          <div className="mb-2 flex items-center gap-2 text-sm text-slate-500">
            <Database size={16} />
            <span>Analyse des données</span>
            <span>/</span>
            <span className="font-medium text-slate-700">
              Statistiques
            </span>
          </div>

          <h1 className="text-2xl font-bold tracking-tight text-slate-900 md:text-3xl">
            Statistiques descriptives
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Exploration statistique, distributions et indicateurs du jeu
            de données actif.
          </p>
        </div>

        <button
          onClick={loadStatistics}
          disabled={loading}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-700 disabled:opacity-50"
        >
          <RefreshCw
            size={16}
            className={loading ? "animate-spin" : ""}
          />
          Actualiser
        </button>
      </div>

      {/* CHARGEMENT */}

      {loading && (
        <div className="flex min-h-64 flex-col items-center justify-center rounded-2xl border border-slate-200 bg-white">
          <Loader2 size={34} className="animate-spin text-blue-600" />
          <p className="mt-4 font-medium text-slate-700">
            Calcul des statistiques...
          </p>
          <p className="mt-1 text-sm text-slate-500">
            Analyse réalisée par le moteur Python.
          </p>
        </div>
      )}

      {/* ERREUR */}

      {!loading && error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 p-6">
          <div className="flex items-start gap-3">
            <AlertCircle size={22} className="mt-0.5 text-red-600" />
            <div>
              <h2 className="font-semibold text-red-800">
                Impossible de charger les statistiques
              </h2>
              <p className="mt-1 text-sm text-red-700">{error}</p>
              <button
                onClick={loadStatistics}
                className="mt-4 rounded-lg bg-red-700 px-4 py-2 text-sm font-semibold text-white hover:bg-red-800"
              >
                Réessayer
              </button>
            </div>
          </div>
        </div>
      )}

      {/* RÉSULTATS */}

      {!loading && result && (
        <>
          {/* JEU DE DONNÉES */}

          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
              <div className="flex items-center gap-3">
                <div className="rounded-xl bg-emerald-50 p-3">
                  <FileSpreadsheet
                    size={23}
                    className="text-emerald-700"
                  />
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

              <div className="flex items-center gap-2 text-sm font-medium text-emerald-700">
                <CheckCircle2 size={17} />
                Analyse effectuée
              </div>
            </div>

            <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-3">
              {[
                {
                  label: "Observations",
                  value: result.dataset.rows,
                },
                {
                  label: "Colonnes",
                  value: result.dataset.columns_count,
                },
                {
                  label: "Dimensions",
                  value: `${formatNumber(result.dataset.rows)} × ${formatNumber(result.dataset.columns_count)}`,
                },
              ].map((item) => (
                <div key={item.label} className="rounded-xl bg-slate-50 p-4">
                  <p className="text-xs uppercase tracking-wide text-slate-400">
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

          {/* INDICATEURS */}

          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard
              title="Variables numériques"
              value={formatNumber(numericEntries.length)}
              subtitle="Variables quantitatives"
              icon={Calculator}
            />
            <MetricCard
              title="Variables catégorielles"
              value={formatNumber(categoricalEntries.length)}
              subtitle="Variables qualitatives"
              icon={Layers}
            />
            <MetricCard
              title="Variables analysées"
              value={formatNumber(totalVariables)}
              subtitle="Dans les deux catégories"
              icon={Hash}
            />
            <MetricCard
              title="Valeurs manquantes"
              value={formatNumber(totalMissing)}
              subtitle="Dans les variables présentées"
              icon={AlertCircle}
            />
          </section>

          {/* RECHERCHE */}

          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <label className="mb-2 block text-sm font-medium text-slate-700">
              Rechercher une variable
            </label>
            <div className="relative">
              <Search
                size={18}
                className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
              />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Nom de la variable..."
                className="w-full rounded-xl border border-slate-200 bg-slate-50 py-3 pl-10 pr-4 text-sm outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
              />
            </div>
          </section>

          {/* VARIABLES NUMÉRIQUES */}

          <section className="space-y-4">
            <SectionTitle
              title="Statistiques des variables numériques"
              description="Distribution, tendance centrale et dispersion."
              icon={BarChart3}
            />

            {filteredNumeric.length === 0 ? (
              <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
                Aucune variable numérique correspondante.
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
                {filteredNumeric.map(([name, values]) => (
                  <div
                    key={name}
                    className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
                  >
                    <div className="flex items-center gap-2 border-b border-slate-100 pb-4">
                      <div className="rounded-lg bg-blue-50 p-2">
                        <Hash size={17} className="text-blue-700" />
                      </div>
                      <h3 className="font-semibold text-slate-900">
                        {name}
                      </h3>
                    </div>

                    <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-3">
                      {[
                        ["Effectif", values.count],
                        ["Somme", values.sum],
                        ["Moyenne", values.mean],
                        ["Médiane", values.median],
                        ["Minimum", values.min],
                        ["Maximum", values.max],
                        ["Écart-type", values.std],
                        ["Variance", values.variance],
                        ["Q1", values.q1],
                        ["Q2", values.q2],
                        ["Q3", values.q3],
                        ["IQR", values.iqr],
                        ["Valeurs uniques", values.unique],
                        ["Valeurs manquantes", values.missing],
                      ].map(([label, value]) => (
                        <div key={String(label)}>
                          <p className="text-xs text-slate-500">
                            {String(label)}
                          </p>
                          <p className="mt-1 font-semibold text-slate-900">
                            {formatNumber(value)}
                          </p>
                        </div>
                      ))}
                    </div>

                    {typeof values.semantic_type === "string" && (
                      <div className="mt-4 rounded-lg bg-blue-50 p-3 text-sm text-blue-800">
                        Type sémantique :{" "}
                        <strong>{values.semantic_type}</strong>
                      </div>
                    )}

                    {values.sum_interpretation !== undefined && (
                      <div className="mt-3 rounded-lg border border-amber-100 bg-amber-50 p-3">
                        <p className="text-xs font-semibold uppercase text-amber-800">
                          Interprétation de la somme
                        </p>
                        <p className="mt-1 text-sm leading-6 text-amber-900">
                          {String(values.sum_interpretation)}
                        </p>
                      </div>
                    )}

                    {values.repeated_values !== undefined && (
                      <details className="mt-3 rounded-lg bg-slate-50 p-3">
                        <summary className="cursor-pointer text-sm font-medium text-slate-700">
                          Valeurs répétées
                        </summary>
                        <pre className="mt-3 overflow-x-auto whitespace-pre-wrap break-words text-xs text-slate-600">
                          {displayJson(values.repeated_values)}
                        </pre>
                      </details>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* VARIABLES CATÉGORIELLES */}

          <section className="space-y-4">
            <SectionTitle
              title="Statistiques des variables catégorielles"
              description="Effectifs, modalités et fréquences relatives."
              icon={Table2}
            />

            {filteredCategorical.length === 0 ? (
              <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
                Aucune variable catégorielle correspondante.
              </div>
            ) : (
              <div className="space-y-4">
                {filteredCategorical.map(([name, values]) => {
                  const modalities = isObject(values.modalities)
                    ? Object.entries(values.modalities)
                    : [];

                  return (
                    <div
                      key={name}
                      className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm"
                    >
                      <div className="flex flex-col justify-between gap-3 border-b border-slate-100 p-5 sm:flex-row sm:items-center">
                        <div>
                          <h3 className="font-semibold text-slate-900">
                            {name}
                          </h3>
                          <p className="mt-1 text-sm text-slate-500">
                            {formatNumber(values.unique)} modalité(s) unique(s)
                          </p>
                        </div>

                        <div className="flex flex-wrap gap-3 text-sm">
                          <span className="rounded-lg bg-violet-50 px-3 py-2 text-violet-800">
                            Effectif : {formatNumber(values.count)}
                          </span>
                          <span className="rounded-lg bg-slate-100 px-3 py-2 text-slate-700">
                            Modalités : {formatNumber(values.unique)}
                          </span>
                        </div>
                      </div>

                      {modalities.length > 0 ? (
                        <div className="overflow-x-auto">
                          <table className="w-full min-w-[500px] text-sm">
                            <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                              <tr>
                                <th className="px-5 py-3 text-left">
                                  Modalité
                                </th>
                                <th className="px-5 py-3 text-right">
                                  Effectif
                                </th>
                                <th className="px-5 py-3 text-right">
                                  Pourcentage
                                </th>
                                <th className="px-5 py-3">
                                  Distribution
                                </th>
                              </tr>
                            </thead>

                            <tbody className="divide-y divide-slate-100">
                              {modalities.map(([modality, raw]) => {
                                const item = isObject(raw) ? raw : {};
                                const count =
                                  typeof item.count === "number"
                                    ? item.count
                                    : 0;
                                const percentage =
                                  typeof item.percentage === "number"
                                    ? item.percentage
                                    : 0;

                                return (
                                  <tr key={modality}>
                                    <td className="px-5 py-3 font-medium text-slate-800">
                                      {modality}
                                    </td>
                                    <td className="px-5 py-3 text-right text-slate-700">
                                      {formatNumber(count)}
                                    </td>
                                    <td className="px-5 py-3 text-right font-medium text-slate-700">
                                      {formatPercentage(percentage)}
                                    </td>
                                    <td className="px-5 py-3">
                                      <div className="flex items-center gap-3">
                                        <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
                                          <div
                                            className="h-full rounded-full bg-violet-500"
                                            style={{
                                              width: `${Math.max(
                                                0,
                                                Math.min(100, percentage)
                                              )}%`,
                                            }}
                                          />
                                        </div>
                                        <span className="w-12 text-right text-xs text-slate-500">
                                          {formatNumber(count)}
                                        </span>
                                      </div>
                                    </td>
                                  </tr>
                                );
                              })}
                            </tbody>
                          </table>
                        </div>
                      ) : (
                        <div className="p-5 text-sm text-slate-500">
                          Détail des modalités non disponible.
                        </div>
                      )}

                      {values.top_modalities !== undefined && (
                        <div className="border-t border-slate-100 bg-slate-50 p-4">
                          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                            Modalités les plus fréquentes
                          </p>
                          <pre className="mt-2 overflow-x-auto whitespace-pre-wrap break-words text-xs text-slate-600">
                            {displayJson(values.top_modalities)}
                          </pre>
                        </div>
                      )}

                      {values.has_tie_for_top === true && (
                        <div className="border-t border-amber-100 bg-amber-50 px-5 py-3 text-sm text-amber-800">
                          Plusieurs modalités partagent la fréquence maximale.
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          {/* ANALYSES COMPLÉMENTAIRES */}

          <section className="space-y-4">
            <SectionTitle
              title="Analyses statistiques complémentaires"
              description="Autres résultats calculés par le moteur Python."
              icon={Activity}
            />

            <div className="grid grid-cols-1 gap-4">
              <ExtraAnalysis
                title="Analyses géographiques"
                description="Répartition et résultats associés aux variables géographiques."
                data={statistics?.geographic}
              />

              <ExtraAnalysis
                title="Analyses textuelles"
                description="Informations descriptives relatives aux variables textuelles."
                data={statistics?.textual}
              />

              <ExtraAnalysis
                title="Analyses croisées"
                description="Résultats des analyses entre plusieurs variables."
                data={statistics?.crossed}
              />

              <ExtraAnalysis
                title="Analyses temporelles"
                description="Évolutions et indicateurs liés aux variables temporelles."
                data={statistics?.temporal}
              />

              <ExtraAnalysis
                title="Corrélations"
                description="Relations statistiques entre les variables numériques."
                data={statistics?.correlations}
              />
            </div>
          </section>

          {/* NOTE MÉTHODOLOGIQUE */}

          <div className="flex items-start gap-3 rounded-xl border border-blue-100 bg-blue-50 p-4">
            <TrendingUp
              size={19}
              className="mt-0.5 shrink-0 text-blue-600"
            />
            <p className="text-sm leading-6 text-blue-800">
              Les statistiques sont calculées par le moteur Python sur le
              feuillet actuellement sélectionné. Les sommes, moyennes,
              dispersions et distributions doivent être interprétées en
              tenant compte de la signification de chaque variable et de
              la structure du jeu de données. Une somme de pourcentages ou
              de scores ne représente pas nécessairement un indicateur
              global.
            </p>
          </div>
        </>
      )}
    </div>
  );
}
