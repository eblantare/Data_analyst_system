
"use client";

import { useMemo, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  RefreshCw,
  Sparkles,
  Table2,
  FileCheck,
  Database,
  Rows3,
  Columns3,
  CalendarDays,
  Type,
  Eraser,
  ArrowRight,
  Loader2,
  Info,
} from "lucide-react";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

interface Dataset {
  name: string;
  rows: number;
  columns_count: number;
  columns: string[];
}

interface CleanResponse {
  status: string;
  message: string;
  dataset: Dataset;
  cleaning_report: Record<string, unknown>;
  preview: Record<string, unknown>[];
}

const REPORT_LABELS: Record<string, string> = {
  columns_renamed: "Colonnes renommées",
  spaces_cleaned: "Espaces superflus supprimés",
  empty_values_converted: "Valeurs vides converties",
  dates_converted: "Dates converties",
};

const REPORT_DESCRIPTIONS: Record<string, string> = {
  columns_renamed: "Harmonisation des noms de variables.",
  spaces_cleaned: "Nettoyage des espaces dans les données.",
  empty_values_converted: "Uniformisation des valeurs manquantes.",
  dates_converted: "Conversion des variables au format date.",
};

function formatValue(value: unknown): string {
  if (value === null || value === undefined || value === "") {
    return "—";
  }

  if (typeof value === "object") {
    return JSON.stringify(value);
  }

  return String(value);
}

function formatLabel(key: string): string {
  return (
    REPORT_LABELS[key] ||
    key.replaceAll("_", " ").replace(/^./, (letter) => letter.toUpperCase())
  );
}

function getReportIcon(key: string) {
  if (key.includes("date")) return CalendarDays;
  if (key.includes("empty")) return Eraser;
  if (key.includes("column")) return Type;
  return Sparkles;
}

function getReportCount(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }

  if (Array.isArray(value)) {
    return value.length;
  }

  if (value && typeof value === "object") {
    const record = value as Record<string, unknown>;

    for (const key of ["count", "total", "nombre"]) {
      const candidate = record[key];

      if (
        typeof candidate === "number" &&
        Number.isFinite(candidate)
      ) {
        return candidate;
      }
    }
  }

  return null;
}

export default function NettoyagePage() {
  const [result, setResult] = useState<CleanResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleCleaning() {
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch(`${API_URL}/api/dataset/clean`, {
        method: "POST",
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Une erreur est survenue pendant le nettoyage."
        );
      }

      setResult(data);
    } catch (err) {
      setError(
        err instanceof TypeError
          ? "Impossible de joindre le serveur FastAPI. Vérifiez que le serveur est démarré."
          : err instanceof Error
            ? err.message
            : "Impossible de réaliser le nettoyage."
      );
    } finally {
      setLoading(false);
    }
  }

  const reportEntries = useMemo(
    () => Object.entries(result?.cleaning_report || {}),
    [result]
  );

  const reportTotal = useMemo(() => {
    return reportEntries.reduce((total, [, value]) => {
      const count = getReportCount(value);
      return total + (count ?? 0);
    }, 0);
  }, [reportEntries]);

  const columns = useMemo(() => {
    if (!result) return [];

    if (result.dataset.columns?.length) {
      return result.dataset.columns;
    }

    return result.preview.length > 0
      ? Object.keys(result.preview[0])
      : [];
  }, [result]);

  return (
    <div className="mx-auto max-w-7xl space-y-7">
      {/* En-tête */}
      <div>
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-blue-100 p-3 text-blue-700">
            <Sparkles size={25} />
          </div>

          <div>
            <h1 className="text-2xl font-bold text-slate-900">
              Nettoyage des données
            </h1>
            <p className="mt-1 text-sm text-slate-500">
              Préparez et harmonisez vos données avant leur analyse.
            </p>
          </div>
        </div>
      </div>

      {/* Présentation du nettoyage */}
      <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
        <div className="grid gap-6 p-6 lg:grid-cols-[1fr_auto] lg:items-center">
          <div>
            <div className="flex items-center gap-2">
              <Database size={19} className="text-blue-700" />
              <h2 className="text-lg font-semibold text-slate-900">
                Préparation du jeu de données
              </h2>
            </div>

            <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-500">
              Le moteur de nettoyage effectue plusieurs opérations
              d'harmonisation : normalisation des noms de colonnes,
              suppression des espaces superflus, traitement des valeurs
              vides et conversion des formats de dates.
            </p>

            <div className="mt-5 grid gap-3 sm:grid-cols-2">
              {[
                {
                  icon: Type,
                  label: "Noms des colonnes",
                  description: "Harmonisation des variables",
                },
                {
                  icon: Eraser,
                  label: "Valeurs et espaces",
                  description: "Nettoyage des contenus",
                },
                {
                  icon: CalendarDays,
                  label: "Formats de dates",
                  description: "Conversion des dates",
                },
                {
                  icon: CheckCircle2,
                  label: "Qualité des données",
                  description: "Préparation à l'analyse",
                },
              ].map((item) => {
                const Icon = item.icon;

                return (
                  <div
                    key={item.label}
                    className="flex items-center gap-3 rounded-xl bg-slate-50 p-3"
                  >
                    <div className="rounded-lg bg-white p-2 text-blue-700 shadow-sm">
                      <Icon size={17} />
                    </div>
                    <div>
                      <p className="text-sm font-medium text-slate-800">
                        {item.label}
                      </p>
                      <p className="text-xs text-slate-500">
                        {item.description}
                      </p>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="flex flex-col gap-3 lg:min-w-[220px]">
            <button
              onClick={handleCleaning}
              disabled={loading}
              className="flex items-center justify-center gap-2 rounded-xl bg-blue-700 px-6 py-3.5 text-sm font-semibold text-white shadow-sm transition hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? (
                <>
                  <RefreshCw size={18} className="animate-spin" />
                  Nettoyage en cours...
                </>
              ) : (
                <>
                  <Sparkles size={18} />
                  Lancer le nettoyage
                </>
              )}
            </button>

            <p className="text-center text-xs text-slate-400">
              Le traitement concerne le jeu de données actif.
            </p>
          </div>
        </div>

        {loading && (
          <div className="h-1 w-full overflow-hidden bg-blue-100">
            <div className="h-full w-1/3 animate-pulse rounded-full bg-blue-600" />
          </div>
        )}
      </section>

      {/* Erreur */}
      {error && (
        <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-red-700">
          <AlertCircle size={21} className="mt-0.5 shrink-0" />
          <div>
            <p className="font-semibold">Erreur de nettoyage</p>
            <p className="mt-1 text-sm">{error}</p>
          </div>
        </div>
      )}

      {/* Résultat */}
      {result && (
        <>
          <div className="flex items-start gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-emerald-800">
            <CheckCircle2 size={22} className="mt-0.5 shrink-0" />
            <div className="min-w-0">
              <p className="font-semibold">Nettoyage terminé</p>
              <p className="mt-1 text-sm">{result.message}</p>
            </div>
          </div>

          {/* Indicateurs */}
          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-center gap-3">
                <div className="rounded-xl bg-blue-50 p-2.5 text-blue-700">
                  <FileCheck size={21} />
                </div>
                <p className="text-sm text-slate-500">
                  Jeu de données
                </p>
              </div>

              <p className="mt-4 truncate font-semibold text-slate-900">
                {result.dataset.name}
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-center gap-3">
                <div className="rounded-xl bg-violet-50 p-2.5 text-violet-700">
                  <Rows3 size={21} />
                </div>
                <p className="text-sm text-slate-500">
                  Observations
                </p>
              </div>

              <p className="mt-4 text-3xl font-bold text-slate-900">
                {Number(result.dataset.rows || 0).toLocaleString("fr-FR")}
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-center gap-3">
                <div className="rounded-xl bg-emerald-50 p-2.5 text-emerald-700">
                  <Columns3 size={21} />
                </div>
                <p className="text-sm text-slate-500">
                  Variables
                </p>
              </div>

              <p className="mt-4 text-3xl font-bold text-slate-900">
                {Number(result.dataset.columns_count || 0).toLocaleString("fr-FR")}
              </p>
            </div>
          </section>

          {/* Rapport */}
          <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="rounded-xl bg-blue-50 p-2.5 text-blue-700">
                  <FileCheck size={21} />
                </div>
                <div>
                  <h2 className="font-bold text-slate-900">
                    Rapport des opérations
                  </h2>
                  <p className="mt-1 text-xs text-slate-500">
                    Détail des transformations réalisées.
                  </p>
                </div>
              </div>

              <span className="rounded-lg bg-blue-50 px-3 py-2 text-xs font-semibold text-blue-700">
                {reportEntries.length} opération(s)
              </span>
            </div>

            {reportEntries.length === 0 ? (
              <div className="mt-5 rounded-xl bg-slate-50 p-6 text-center">
                <Info size={23} className="mx-auto text-slate-400" />
                <p className="mt-2 text-sm text-slate-600">
                  Aucune opération détaillée à afficher.
                </p>
              </div>
            ) : (
              <div className="mt-5 grid gap-3 sm:grid-cols-2">
                {reportEntries.map(([key, value]) => {
                  const Icon = getReportIcon(key);
                  const count = getReportCount(value);

                  return (
                    <div
                      key={key}
                      className="rounded-xl border border-slate-200 p-4 transition hover:border-blue-200 hover:bg-slate-50/70"
                    >
                      <div className="flex items-start gap-3">
                        <div className="rounded-lg bg-blue-50 p-2.5 text-blue-700">
                          <Icon size={19} />
                        </div>

                        <div className="min-w-0 flex-1">
                          <p className="text-sm font-semibold text-slate-800">
                            {formatLabel(key)}
                          </p>

                          {REPORT_DESCRIPTIONS[key] && (
                            <p className="mt-1 text-xs text-slate-500">
                              {REPORT_DESCRIPTIONS[key]}
                            </p>
                          )}

                          <div className="mt-3 break-words text-sm text-slate-700">
                            {count !== null ? (
                              <span className="font-semibold">
                                {count.toLocaleString("fr-FR")}
                                {Array.isArray(value)
                                  ? " élément(s)"
                                  : " opération(s)"}
                              </span>
                            ) : (
                              <span>{formatValue(value)}</span>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {reportTotal > 0 && (
              <div className="mt-5 flex items-center justify-between rounded-xl bg-slate-50 px-4 py-3">
                <span className="text-sm font-medium text-slate-600">
                  Total des éléments comptabilisés
                </span>
                <span className="text-lg font-bold text-slate-900">
                  {reportTotal.toLocaleString("fr-FR")}
                </span>
              </div>
            )}
          </section>

          {/* Aperçu */}
          <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 p-5 sm:p-6">
              <div className="flex items-center gap-3">
                <div className="rounded-xl bg-violet-50 p-2.5 text-violet-700">
                  <Table2 size={21} />
                </div>
                <div>
                  <h2 className="font-bold text-slate-900">
                    Aperçu des données nettoyées
                  </h2>
                  <p className="mt-1 text-xs text-slate-500">
                    Premières observations disponibles après traitement.
                  </p>
                </div>
              </div>

              <span className="rounded-lg bg-slate-100 px-3 py-2 text-xs font-medium text-slate-600">
                {result.preview.length} ligne(s) affichée(s)
              </span>
            </div>

            {result.preview.length === 0 ? (
              <div className="p-8 text-center">
                <Table2 size={28} className="mx-auto text-slate-300" />
                <p className="mt-3 text-sm text-slate-500">
                  Aucun aperçu disponible.
                </p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full min-w-max border-collapse text-left text-xs">
                  <thead>
                    <tr className="bg-slate-50">
                      {columns.map((column) => (
                        <th
                          key={column}
                          className="whitespace-nowrap border-b border-slate-200 px-4 py-3 font-semibold text-slate-600"
                        >
                          {column}
                        </th>
                      ))}
                    </tr>
                  </thead>

                  <tbody>
                    {result.preview.map((row, index) => (
                      <tr
                        key={index}
                        className="transition hover:bg-blue-50/50"
                      >
                        {columns.map((column) => (
                          <td
                            key={column}
                            className="max-w-xs truncate border-b border-slate-100 px-4 py-3 text-slate-700"
                            title={formatValue(row[column])}
                          >
                            {formatValue(row[column])}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3 text-xs text-slate-500">
              <Info size={14} />
              <span>
                Cet aperçu présente les lignes retournées par le moteur de nettoyage.
              </span>
            </div>
          </section>

          {/* Navigation */}
          <div className="flex justify-end">
            <a
              href="/profilage"
              className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-5 py-3 text-sm font-semibold text-white transition hover:bg-slate-700"
            >
              Continuer vers le profilage
              <ArrowRight size={17} />
            </a>
          </div>
        </>
      )}
    </div>
  );
}
