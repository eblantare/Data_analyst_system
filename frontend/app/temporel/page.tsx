
"use client";

import { useEffect, useMemo, useState } from "react";
import {
  CalendarDays,
  RefreshCw,
  Search,
  AlertCircle,
  TrendingUp,
  Clock3,
} from "lucide-react";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

interface StatisticsResponse {
  status: string;
  dataset?: {
    name?: string;
    rows?: number;
    columns_count?: number;
  };
  statistics?: Record<string, unknown>;
}

function label(value: string) {
  return value
    .replaceAll("_", " ")
    .replaceAll(" selon ", " — ")
    .replace(/\s+/g, " ")
    .trim();
}

function display(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function ResultContent({ value }: { value: unknown }) {
  if (value === null || value === undefined) {
    return <span className="text-slate-400">Aucune valeur disponible</span>;
  }

  if (Array.isArray(value)) {
    if (value.length === 0) {
      return <span className="text-slate-400">Aucun résultat</span>;
    }

    if (value.every(
      (item) => item !== null && typeof item === "object" && !Array.isArray(item)
    )) {
      const columns = Array.from(
        new Set(value.flatMap((item) => Object.keys(item as object)))
      );

      return (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-100">
              <tr>
                {columns.map((column) => (
                  <th key={column} className="whitespace-nowrap px-4 py-3 font-semibold text-slate-700">
                    {label(column)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {value.map((item, index) => (
                <tr key={index} className="border-t border-slate-100">
                  {columns.map((column) => (
                    <td key={column} className="whitespace-nowrap px-4 py-3 text-slate-600">
                      {display((item as Record<string, unknown>)[column])}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
    }

    return (
      <div className="space-y-2">
        {value.map((item, index) => (
          <div key={index} className="rounded-lg bg-slate-50 p-3 text-sm text-slate-700">
            {typeof item === "object" ? (
              <pre className="whitespace-pre-wrap break-words">
                {JSON.stringify(item, null, 2)}
              </pre>
            ) : (
              display(item)
            )}
          </div>
        ))}
      </div>
    );
  }

  if (typeof value === "object") {
    return (
      <div className="grid gap-3 sm:grid-cols-2">
        {Object.entries(value as Record<string, unknown>).map(([key, item]) => (
          <div key={key} className="rounded-lg bg-slate-50 p-3">
            <p className="mb-1 text-xs font-medium uppercase tracking-wide text-slate-500">
              {label(key)}
            </p>
            <p className="break-words text-sm font-semibold text-slate-800">
              {display(item)}
            </p>
          </div>
        ))}
      </div>
    );
  }

  return <span className="font-semibold text-slate-800">{display(value)}</span>;
}

export default function TemporelPage() {
  const [data, setData] = useState<StatisticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");

  async function loadData() {
    setLoading(true);
    setError("");

    try {
      const response = await fetch(
        `${API_URL}/api/dataset/statistics`,
        { cache: "no-store" }
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(
          result.detail || "Impossible de récupérer les statistiques."
        );
      }

      setData(result);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Une erreur est survenue."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  const temporalResults = useMemo(() => {
    const statistics = data?.statistics || {};
    const temporal = statistics.temporal ?? {};

    if (Array.isArray(temporal)) {
      return temporal.map((item, index) => [
        `Indicateur ${index + 1}`,
        item,
      ] as [string, unknown]);
    }

    if (temporal && typeof temporal === "object") {
      return Object.entries(temporal);
    }

    return [];
  }, [data]);

  const filteredResults = temporalResults.filter(([key, value]) =>
    `${key} ${JSON.stringify(value)}`
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  return (
    <div className="space-y-8">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-violet-100 p-3 text-violet-700">
            <CalendarDays size={25} />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-800">
              Analyse temporelle
            </h1>
            <p className="mt-1 text-sm text-slate-500">
              Étudiez l'évolution des indicateurs dans le temps.
            </p>
          </div>
        </div>

        <button
          onClick={loadData}
          disabled={loading}
          className="flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60"
        >
          <RefreshCw size={17} className={loading ? "animate-spin" : ""} />
          Actualiser
        </button>
      </header>

      {data?.dataset && (
        <section className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <p className="text-sm text-slate-500">Jeu de données</p>
            <p className="mt-2 truncate font-semibold text-slate-800">
              {data.dataset.name || "Dataset actif"}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <p className="text-sm text-slate-500">Observations</p>
            <p className="mt-2 text-2xl font-bold text-slate-800">
              {(data.dataset.rows ?? 0).toLocaleString("fr-FR")}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <p className="text-sm text-slate-500">Indicateurs temporels</p>
            <p className="mt-2 text-2xl font-bold text-slate-800">
              {temporalResults.length.toLocaleString("fr-FR")}
            </p>
          </div>
        </section>
      )}

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-center gap-2">
            <TrendingUp className="text-violet-700" size={21} />
            <h2 className="text-lg font-semibold text-slate-800">
              Évolution des indicateurs
            </h2>
          </div>

          <div className="relative w-full sm:max-w-xs">
            <Search
              size={18}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
            />
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Rechercher un indicateur..."
              className="w-full rounded-xl border border-slate-200 py-2.5 pl-10 pr-3 text-sm outline-none focus:border-violet-500 focus:ring-2 focus:ring-violet-100"
            />
          </div>
        </div>

        {loading ? (
          <div className="flex items-center justify-center gap-3 py-16 text-slate-500">
            <RefreshCw className="animate-spin" size={20} />
            Chargement des données temporelles...
          </div>
        ) : error ? (
          <div className="mt-5 flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-red-700">
            <AlertCircle size={20} className="mt-0.5 shrink-0" />
            <p className="text-sm">{error}</p>
          </div>
        ) : filteredResults.length === 0 ? (
          <div className="py-16 text-center">
            <Clock3 className="mx-auto mb-4 text-slate-300" size={42} />
            <h3 className="font-semibold text-slate-700">
              {temporalResults.length === 0
                ? "Aucun résultat temporel disponible"
                : "Aucun indicateur correspondant"}
            </h3>
            <p className="mx-auto mt-2 max-w-lg text-sm text-slate-500">
              {temporalResults.length === 0
                ? "Le moteur statistique ne fournit actuellement aucun résultat temporel pour ce jeu de données."
                : "Essayez un autre terme de recherche."}
            </p>
          </div>
        ) : (
          <div className="mt-6 space-y-5">
            <p className="text-sm text-slate-500">
              {filteredResults.length} indicateur(s) affiché(s)
            </p>

            {filteredResults.map(([key, value]) => (
              <article
                key={key}
                className="overflow-hidden rounded-xl border border-slate-200"
              >
                <div className="border-b border-slate-200 bg-slate-50 px-5 py-4">
                  <h3 className="font-semibold text-slate-800">
                    {label(key)}
                  </h3>
                </div>
                <div className="p-5">
                  <ResultContent value={value} />
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
