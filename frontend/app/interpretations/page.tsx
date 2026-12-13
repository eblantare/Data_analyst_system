
"use client";

import { useEffect, useMemo, useState } from "react";
import {
  BookOpenText,
  RefreshCw,
  Search,
  AlertCircle,
  Lightbulb,
  FileText,
  MessageSquareText,
  Database,
  ChartNoAxesCombined,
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

type InterpretationItem = {
  key: string;
  value: unknown;
};

function formatLabel(value: string) {
  return value
    .replaceAll("_", " ")
    .replaceAll(" selon ", " — ")
    .replace(/\s+/g, " ")
    .trim()
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function formatValue(value: unknown): string {
  if (value === null || value === undefined) return "—";

  if (typeof value === "object") {
    return JSON.stringify(value, null, 2);
  }

  return String(value);
}

function InterpretationContent({ value }: { value: unknown }) {
  if (value === null || value === undefined || value === "") {
    return (
      <p className="text-sm italic text-slate-400">
        Aucune interprétation disponible.
      </p>
    );
  }

  if (Array.isArray(value)) {
    if (value.length === 0) {
      return <p className="text-sm text-slate-400">Aucun résultat.</p>;
    }

    return (
      <div className="space-y-3">
        {value.map((item, index) => (
          <div
            key={index}
            className="rounded-xl border border-slate-100 bg-slate-50 p-4"
          >
            {typeof item === "object" && item !== null ? (
              <pre className="whitespace-pre-wrap break-words text-sm leading-6 text-slate-700">
                {JSON.stringify(item, null, 2)}
              </pre>
            ) : (
              <p className="whitespace-pre-wrap text-sm leading-7 text-slate-700">
                {formatValue(item)}
              </p>
            )}
          </div>
        ))}
      </div>
    );
  }

  if (typeof value === "object") {
    return (
      <div className="grid gap-3 sm:grid-cols-2">
        {Object.entries(value as Record<string, unknown>).map(
          ([key, item]) => (
            <div
              key={key}
              className="rounded-xl border border-slate-100 bg-slate-50 p-4"
            >
              <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                {formatLabel(key)}
              </p>

              {typeof item === "object" && item !== null ? (
                <pre className="whitespace-pre-wrap break-words text-xs leading-6 text-slate-700">
                  {JSON.stringify(item, null, 2)}
                </pre>
              ) : (
                <p className="whitespace-pre-wrap text-sm leading-7 text-slate-700">
                  {formatValue(item)}
                </p>
              )}
            </div>
          )
        )}
      </div>
    );
  }

  return (
    <p className="whitespace-pre-wrap text-sm leading-7 text-slate-700">
      {formatValue(value)}
    </p>
  );
}

function extractInterpretations(
  statistics: Record<string, unknown>
): InterpretationItem[] {
  const results: InterpretationItem[] = [];

  function addEntries(label: string, value: unknown) {
    if (Array.isArray(value)) {
      value.forEach((item, index) => {
        results.push({
          key: `${label} — ${index + 1}`,
          value: item,
        });
      });
      return;
    }

    if (value && typeof value === "object") {
      const entries = Object.entries(value as Record<string, unknown>);

      if (entries.length === 0) {
        results.push({ key: label, value });
        return;
      }

      entries.forEach(([key, item]) => {
        results.push({
          key: label ? `${label} — ${key}` : key,
          value: item,
        });
      });
      return;
    }

    results.push({ key: label, value });
  }

  function walk(
    value: unknown,
    path: string[] = []
  ) {
    if (!value || typeof value !== "object") return;

    if (Array.isArray(value)) {
      value.forEach((item, index) => {
        walk(item, [...path, String(index + 1)]);
      });
      return;
    }

    const object = value as Record<string, unknown>;

    for (const [key, item] of Object.entries(object)) {
      const normalizedKey = key.toLowerCase();

      if (
        normalizedKey === "interpretation" ||
        normalizedKey === "interpretations"
      ) {
        const label =
          path.length > 0
            ? path.map(formatLabel).join(" — ")
            : "Interprétations générales";

        addEntries(label, item);
        continue;
      }

      if (item && typeof item === "object") {
        walk(item, [...path, key]);
      }
    }
  }

  walk(statistics);

  return results.filter(
    (item) =>
      item.value !== null &&
      item.value !== undefined &&
      item.value !== ""
  );
}

export default function InterpretationsPage() {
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
          result.detail ||
            "Impossible de récupérer les interprétations."
        );
      }

      setData(result);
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
    loadData();
  }, []);

  const interpretationResults = useMemo(() => {
    return extractInterpretations(data?.statistics || {});
  }, [data]);

  const filteredResults = useMemo(() => {
    const term = search.trim().toLowerCase();

    if (!term) return interpretationResults;

    return interpretationResults.filter(({ key, value }) =>
      `${key} ${JSON.stringify(value)}`
        .toLowerCase()
        .includes(term)
    );
  }, [interpretationResults, search]);

  return (
    <div className="space-y-8">
      {/* En-tête */}
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-amber-100 p-3 text-amber-700">
            <BookOpenText size={25} />
          </div>

          <div>
            <h1 className="text-2xl font-bold text-slate-800">
              Interprétations statistiques
            </h1>
            <p className="mt-1 text-sm text-slate-500">
              Comprenez les résultats, les tendances et les enseignements
              issus de vos données.
            </p>
          </div>
        </div>

        <button
          onClick={loadData}
          disabled={loading}
          className="flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:opacity-60"
        >
          <RefreshCw
            size={17}
            className={loading ? "animate-spin" : ""}
          />
          Actualiser
        </button>
      </header>

      {/* Indicateurs */}
      {data?.dataset && (
        <section className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center gap-2 text-sm text-slate-500">
              <Database size={17} />
              Jeu de données
            </div>
            <p className="mt-3 truncate font-semibold text-slate-800">
              {data.dataset.name || "Dataset actif"}
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center gap-2 text-sm text-slate-500">
              <ChartNoAxesCombined size={17} />
              Observations
            </div>
            <p className="mt-3 text-2xl font-bold text-slate-800">
              {(data.dataset.rows ?? 0).toLocaleString("fr-FR")}
            </p>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center gap-2 text-sm text-slate-500">
              <MessageSquareText size={17} />
              Interprétations
            </div>
            <p className="mt-3 text-2xl font-bold text-amber-700">
              {interpretationResults.length.toLocaleString("fr-FR")}
            </p>
          </div>
        </section>
      )}

      {/* Information méthodologique */}
      <section className="rounded-2xl border border-amber-100 bg-amber-50 p-5">
        <div className="flex items-start gap-3">
          <Lightbulb
            className="mt-0.5 shrink-0 text-amber-700"
            size={22}
          />

          <div>
            <h2 className="font-semibold text-amber-900">
              Comment lire ces interprétations ?
            </h2>
            <p className="mt-2 text-sm leading-6 text-amber-800">
              Les commentaires facilitent la compréhension des résultats
              statistiques. Leur lecture doit tenir compte du contexte,
              de la qualité des données, du nombre d'observations et de la
              nature de chaque indicateur. Une moyenne, un score ou une
              proportion ne se prête pas toujours à la même interprétation.
            </p>
          </div>
        </div>
      </section>

      {/* Résultats */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-center gap-2">
            <FileText className="text-amber-700" size={21} />
            <h2 className="text-lg font-semibold text-slate-800">
              Résultats et commentaires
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
              className="w-full rounded-xl border border-slate-200 bg-white py-2.5 pl-10 pr-3 text-sm outline-none transition focus:border-amber-500 focus:ring-2 focus:ring-amber-100"
            />
          </div>
        </div>

        {loading ? (
          <div className="flex items-center justify-center gap-3 py-16 text-slate-500">
            <RefreshCw className="animate-spin" size={20} />
            Chargement des interprétations...
          </div>
        ) : error ? (
          <div className="mt-5 flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-red-700">
            <AlertCircle
              size={20}
              className="mt-0.5 shrink-0"
            />
            <p className="text-sm">{error}</p>
          </div>
        ) : filteredResults.length === 0 ? (
          <div className="py-16 text-center">
            <BookOpenText
              className="mx-auto mb-4 text-slate-300"
              size={42}
            />

            <h3 className="font-semibold text-slate-700">
              {interpretationResults.length === 0
                ? "Aucune interprétation détectée"
                : "Aucun résultat correspondant"}
            </h3>

            <p className="mx-auto mt-2 max-w-lg text-sm leading-6 text-slate-500">
              {interpretationResults.length === 0
                ? "La réponse statistique ne contient pas encore de champs d'interprétation identifiables. Les statistiques restent accessibles dans la rubrique Statistiques."
                : "Essaie avec un autre mot-clé ou le nom d'un indicateur."}
            </p>
          </div>
        ) : (
          <div className="mt-6 space-y-5">
            <div className="flex items-center justify-between gap-3">
              <p className="text-sm text-slate-500">
                {filteredResults.length} résultat(s) affiché(s)
              </p>

              {search && (
                <button
                  onClick={() => setSearch("")}
                  className="text-sm font-medium text-amber-700 hover:text-amber-800"
                >
                  Effacer la recherche
                </button>
              )}
            </div>

            {filteredResults.map(({ key, value }, index) => (
              <article
                key={`${key}-${index}`}
                className="overflow-hidden rounded-xl border border-slate-200 transition hover:border-amber-200"
              >
                <div className="flex items-center gap-3 border-b border-slate-200 bg-slate-50 px-5 py-4">
                  <div className="rounded-lg bg-amber-100 p-2 text-amber-700">
                    <BookOpenText size={17} />
                  </div>

                  <h3 className="font-semibold text-slate-800">
                    {formatLabel(key)}
                  </h3>
                </div>

                <div className="p-5">
                  <InterpretationContent value={value} />
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
