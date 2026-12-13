
"use client";

import { useEffect, useMemo, useState } from "react";
import {
  BarChart3,
  RefreshCw,
  AlertCircle,
  Search,
  ChartColumn,
  Database,
} from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";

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

const COLORS = [
  "#2563eb",
  "#0891b2",
  "#7c3aed",
  "#059669",
  "#d97706",
  "#db2777",
  "#64748b",
];

function formatLabel(value: string) {
  return value.replaceAll("_", " ").replace(/\s+/g, " ").trim();
}

function extractNumericValues(value: unknown): Record<string, number> | null {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return null;
  }

  const result: Record<string, number> = {};

  for (const [key, item] of Object.entries(value)) {
    if (
      typeof item === "number" &&
      Number.isFinite(item)
    ) {
      result[key] = item;
    }
  }

  return Object.keys(result).length > 0 ? result : null;
}

export default function GraphiquesPage() {
  const [data, setData] = useState<StatisticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [chartType, setChartType] = useState<"bar" | "pie">("bar");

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

  const numericIndicators = useMemo(() => {
    const numeric = data?.statistics?.numeric;

    if (!numeric || typeof numeric !== "object" || Array.isArray(numeric)) {
      return [];
    }

    return Object.entries(numeric)
      .map(([name, value]) => {
        const values = extractNumericValues(value);

        if (!values) return null;

        return {
          name,
          values,
        };
      })
      .filter(
        (item): item is { name: string; values: Record<string, number> } =>
          item !== null
      );
  }, [data]);

  const filteredIndicators = numericIndicators.filter((item) =>
    formatLabel(item.name).toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-8">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-blue-100 p-3 text-blue-700">
            <BarChart3 size={25} />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-800">
              Visualisation graphique
            </h1>
            <p className="mt-1 text-sm text-slate-500">
              Explorez graphiquement les indicateurs statistiques.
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
            <p className="text-sm text-slate-500">Indicateurs numériques</p>
            <p className="mt-2 text-2xl font-bold text-slate-800">
              {numericIndicators.length.toLocaleString("fr-FR")}
            </p>
          </div>
        </section>
      )}

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
          <div className="flex items-center gap-2">
            <ChartColumn className="text-blue-700" size={21} />
            <h2 className="text-lg font-semibold text-slate-800">
              Paramètres de visualisation
            </h2>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => setChartType("bar")}
              className={`rounded-lg px-4 py-2 text-sm font-medium ${
                chartType === "bar"
                  ? "bg-blue-700 text-white"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              Histogramme
            </button>
            <button
              onClick={() => setChartType("pie")}
              className={`rounded-lg px-4 py-2 text-sm font-medium ${
                chartType === "pie"
                  ? "bg-blue-700 text-white"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              Circulaire
            </button>
          </div>
        </div>

        <div className="relative mt-5 max-w-md">
          <Search
            size={18}
            className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
          />
          <input
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Rechercher un indicateur..."
            className="w-full rounded-xl border border-slate-200 py-2.5 pl-10 pr-3 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
          />
        </div>
      </section>

      {loading ? (
        <div className="flex items-center justify-center gap-3 rounded-2xl border border-slate-200 bg-white py-16 text-slate-500">
          <RefreshCw className="animate-spin" size={20} />
          Chargement des indicateurs...
        </div>
      ) : error ? (
        <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-red-700">
          <AlertCircle size={20} className="mt-0.5 shrink-0" />
          <p className="text-sm">{error}</p>
        </div>
      ) : filteredIndicators.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white py-16 text-center">
          <Database className="mx-auto mb-4 text-slate-300" size={42} />
          <h3 className="font-semibold text-slate-700">
            Aucun indicateur numérique disponible
          </h3>
          <p className="mx-auto mt-2 max-w-lg text-sm text-slate-500">
            Importez un jeu de données et vérifiez que le profilage statistique
            contient des variables numériques.
          </p>
        </div>
      ) : (
        <section className="grid gap-6 xl:grid-cols-2">
          {filteredIndicators.map((indicator) => {
            const chartData = Object.entries(indicator.values).map(
              ([key, value]) => ({
                name: formatLabel(key),
                value,
              })
            );

            return (
              <article
                key={indicator.name}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <div className="mb-5">
                  <h3 className="font-semibold text-slate-800">
                    {formatLabel(indicator.name)}
                  </h3>
                  <p className="mt-1 text-xs text-slate-500">
                    Synthèse des valeurs statistiques disponibles
                  </p>
                </div>

                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    {chartType === "bar" ? (
                      <BarChart
                        data={chartData}
                        margin={{ top: 10, right: 15, left: 5, bottom: 35 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" vertical={false} />
                        <XAxis
                          dataKey="name"
                          angle={-25}
                          textAnchor="end"
                          interval={0}
                          height={65}
                          tick={{ fontSize: 11 }}
                        />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Bar
                          dataKey="value"
                          name="Valeur"
                          fill="#2563eb"
                          radius={[5, 5, 0, 0]}
                        />
                      </BarChart>
                    ) : (
                      <PieChart>
                        <Pie
                          data={chartData}
                          dataKey="value"
                          nameKey="name"
                          cx="50%"
                          cy="45%"
                          outerRadius={90}
                          label
                        >
                          {chartData.map((entry, index) => (
                            <Cell
                              key={entry.name}
                              fill={COLORS[index % COLORS.length]}
                            />
                          ))}
                        </Pie>
                        <Tooltip />
                        <Legend />
                      </PieChart>
                    )}
                  </ResponsiveContainer>
                </div>
              </article>
            );
          })}
        </section>
      )}
    </div>
  );
}
