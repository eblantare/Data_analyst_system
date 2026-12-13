
"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Database,
  RefreshCw,
  FileSpreadsheet,
  Rows3,
  Columns3,
  Search,
  AlertCircle,
  Loader2,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ArrowUpDown,
  ArrowUp,
  ArrowDown,
  Filter,
  X,
} from "lucide-react";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

interface SheetInfo {
  name: string;
  rows: number;
  columns: number;
}

interface DatasetInfo {
  id: string;
  name: string;
  format: string;
  rows: number;
  columns_count: number;
  columns: string[];
  preview: Record<string, unknown>[];
  selected_sheet: string | null;
  sheets: SheetInfo[];
  imported_at: string;
}

type SortDirection = "asc" | "desc";

export default function DonneesPage() {
  const [dataset, setDataset] = useState<DatasetInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [sheetLoading, setSheetLoading] = useState(false);
  const [error, setError] = useState("");

  const [search, setSearch] = useState("");
  const [selectedColumn, setSelectedColumn] = useState("");
  const [sortColumn, setSortColumn] = useState("");
  const [sortDirection, setSortDirection] =
    useState<SortDirection>("asc");

  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);

  const loadDataset = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${API_URL}/api/dataset/active`, {
        cache: "no-store",
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Impossible de charger les données."
        );
      }

      if (!data.active || !data.dataset) {
        setDataset(null);
        return;
      }

      const raw = data.dataset;

      const normalized: DatasetInfo = {
        id: raw.id || "",
        name: raw.name || raw.original_name || "Fichier importé",
        format: raw.format || "Inconnu",
        rows: Number(raw.rows || 0),
        columns_count: Number(raw.columns_count || 0),
        columns: Array.isArray(raw.columns) ? raw.columns : [],
        preview: Array.isArray(raw.preview) ? raw.preview : [],
        selected_sheet: raw.selected_sheet || null,
        sheets: Array.isArray(raw.sheets) ? raw.sheets : [],
        imported_at: raw.imported_at || "",
      };

      try {
        const sheetsResponse = await fetch(
          `${API_URL}/api/dataset/sheets`,
          { cache: "no-store" }
        );

        if (sheetsResponse.ok) {
          const sheetsData = await sheetsResponse.json();
          normalized.sheets = sheetsData.sheets || [];
          normalized.selected_sheet =
            sheetsData.selected_sheet || normalized.selected_sheet;
        }
      } catch {
        // Les métadonnées déjà disponibles restent utilisables.
      }

      setDataset(normalized);
      setCurrentPage(1);
      setSearch("");
      setSelectedColumn("");
      setSortColumn("");
    } catch (err) {
      setError(
        err instanceof TypeError
          ? "Impossible de joindre le serveur FastAPI."
          : err instanceof Error
            ? err.message
            : "Une erreur est survenue."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDataset();
  }, [loadDataset]);

  const handleSheetChange = async (sheetName: string) => {
    if (!sheetName || !dataset) return;

    setSheetLoading(true);
    setError("");

    try {
      const response = await fetch(`${API_URL}/api/dataset/sheet`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ sheet_name: sheetName }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Impossible de changer de feuille."
        );
      }

      const updated = data.dataset || {};

      setDataset((previous) => {
        if (!previous) return previous;

        return {
          ...previous,
          ...updated,
          selected_sheet: updated.selected_sheet || sheetName,
          preview: Array.isArray(updated.preview)
            ? updated.preview
            : Array.isArray(data.preview)
              ? data.preview
              : previous.preview,
          columns: Array.isArray(updated.columns)
            ? updated.columns
            : previous.columns,
          sheets: previous.sheets,
        };
      });

      setCurrentPage(1);
      setSearch("");
      setSelectedColumn("");
      setSortColumn("");
    } catch (err) {
      setError(
        err instanceof TypeError
          ? "Impossible de joindre le serveur FastAPI."
          : err instanceof Error
            ? err.message
            : "Erreur pendant le changement de feuille."
      );
    } finally {
      setSheetLoading(false);
    }
  };

  const columns = useMemo(() => {
    if (!dataset) return [];

    if (dataset.columns.length > 0) return dataset.columns;

    return dataset.preview.length > 0
      ? Object.keys(dataset.preview[0])
      : [];
  }, [dataset]);

  const filteredRows = useMemo(() => {
    if (!dataset) return [];

    const term = search.trim().toLowerCase();

    let result = dataset.preview.filter((row) => {
      if (!term) return true;

      if (selectedColumn) {
        return String(row[selectedColumn] ?? "")
          .toLowerCase()
          .includes(term);
      }

      return Object.values(row).some((value) =>
        String(value ?? "").toLowerCase().includes(term)
      );
    });

    if (sortColumn) {
      result = [...result].sort((a, b) => {
        const first = a[sortColumn];
        const second = b[sortColumn];

        const firstText = String(first ?? "");
        const secondText = String(second ?? "");

        const firstNumber = Number(first);
        const secondNumber = Number(second);

        let comparison = 0;

        if (
          first !== null &&
          second !== null &&
          first !== "" &&
          second !== "" &&
          Number.isFinite(firstNumber) &&
          Number.isFinite(secondNumber)
        ) {
          comparison = firstNumber - secondNumber;
        } else {
          comparison = firstText.localeCompare(
            secondText,
            "fr",
            { numeric: true, sensitivity: "base" }
          );
        }

        return sortDirection === "asc" ? comparison : -comparison;
      });
    }

    return result;
  }, [dataset, search, selectedColumn, sortColumn, sortDirection]);

  const totalPages = Math.max(
    1,
    Math.ceil(filteredRows.length / pageSize)
  );

  const paginatedRows = useMemo(() => {
    const start = (currentPage - 1) * pageSize;
    return filteredRows.slice(start, start + pageSize);
  }, [filteredRows, currentPage, pageSize]);

  const startRow =
    filteredRows.length === 0 ? 0 : (currentPage - 1) * pageSize + 1;

  const endRow = Math.min(currentPage * pageSize, filteredRows.length);

  useEffect(() => {
    setCurrentPage(1);
  }, [search, selectedColumn, pageSize]);

  useEffect(() => {
    if (currentPage > totalPages) {
      setCurrentPage(totalPages);
    }
  }, [currentPage, totalPages]);

  const handleSort = (column: string) => {
    if (sortColumn === column) {
      setSortDirection((previous) =>
        previous === "asc" ? "desc" : "asc"
      );
    } else {
      setSortColumn(column);
      setSortDirection("asc");
    }
    setCurrentPage(1);
  };

  const clearFilters = () => {
    setSearch("");
    setSelectedColumn("");
    setSortColumn("");
    setSortDirection("asc");
    setCurrentPage(1);
  };

  const formatDate = (value: string) => {
    if (!value) return "Non disponible";

    const date = new Date(value);

    return Number.isNaN(date.getTime())
      ? value
      : date.toLocaleString("fr-FR");
  };

  const formatValue = (value: unknown) => {
    if (value === null || value === undefined || value === "") {
      return "—";
    }

    if (typeof value === "object") {
      return JSON.stringify(value);
    }

    return String(value);
  };

  if (loading) {
    return (
      <div className="flex min-h-[400px] items-center justify-center">
        <Loader2 className="animate-spin text-slate-600" size={32} />
        <span className="ml-3 text-sm text-slate-500">
          Chargement des données...
        </span>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl space-y-7">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Exploration des données
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Consultez, recherchez, filtrez et explorez vos observations.
          </p>
        </div>

        <button
          onClick={loadDataset}
          disabled={loading || sheetLoading}
          className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50 disabled:opacity-50"
        >
          <RefreshCw size={16} />
          Actualiser
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          <AlertCircle size={19} />
          <span>{error}</span>
        </div>
      )}

      {!dataset ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
          <Database size={42} className="mx-auto text-slate-300" />

          <h2 className="mt-4 text-lg font-semibold text-slate-800">
            Aucun jeu de données actif
          </h2>

          <p className="mt-2 text-sm text-slate-500">
            Importez un fichier Excel ou CSV pour commencer l'exploration.
          </p>

          <a
            href="/importer"
            className="mt-5 inline-flex rounded-xl bg-slate-900 px-5 py-3 text-sm font-medium text-white hover:bg-slate-700"
          >
            Importer un fichier
          </a>
        </div>
      ) : (
        <>
          <div className="rounded-2xl border border-slate-200 bg-white p-5">
            <div className="flex items-start gap-4">
              <div className="rounded-xl bg-emerald-50 p-3 text-emerald-700">
                <FileSpreadsheet size={25} />
              </div>

              <div className="min-w-0 flex-1">
                <h2 className="truncate font-bold text-slate-900">
                  {dataset.name}
                </h2>

                <p className="mt-1 text-sm text-slate-500">
                  Format : {dataset.format}
                  {dataset.selected_sheet
                    ? ` · Feuille : ${dataset.selected_sheet}`
                    : ""}
                </p>

                <p className="mt-1 text-xs text-slate-400">
                  Importé le {formatDate(dataset.imported_at)}
                </p>
              </div>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-5">
              <div className="flex items-center gap-3">
                <Rows3 className="text-blue-600" size={22} />
                <span className="text-sm text-slate-500">Observations</span>
              </div>
              <p className="mt-3 text-3xl font-bold text-slate-900">
                {dataset.rows.toLocaleString("fr-FR")}
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5">
              <div className="flex items-center gap-3">
                <Columns3 className="text-violet-600" size={22} />
                <span className="text-sm text-slate-500">Variables</span>
              </div>
              <p className="mt-3 text-3xl font-bold text-slate-900">
                {dataset.columns_count.toLocaleString("fr-FR")}
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5">
              <div className="flex items-center gap-3">
                <Database className="text-emerald-600" size={22} />
                <span className="text-sm text-slate-500">Feuilles Excel</span>
              </div>
              <p className="mt-3 text-3xl font-bold text-slate-900">
                {dataset.sheets.length ||
                  (dataset.format === "Excel" ? "—" : 1)}
              </p>
            </div>
          </div>

          {dataset.sheets.length > 0 && (
            <div className="rounded-2xl border border-slate-200 bg-white p-5">
              <label className="mb-2 block text-sm font-semibold text-slate-700">
                Feuille de calcul active
              </label>

              <div className="relative max-w-md">
                <select
                  value={dataset.selected_sheet || ""}
                  onChange={(event) =>
                    handleSheetChange(event.target.value)
                  }
                  disabled={sheetLoading}
                  className="w-full appearance-none rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 pr-10 text-sm outline-none focus:border-slate-500 disabled:opacity-50"
                >
                  {dataset.sheets.map((sheet) => (
                    <option key={sheet.name} value={sheet.name}>
                      {sheet.name} ({sheet.rows} lignes, {sheet.columns} colonnes)
                    </option>
                  ))}
                </select>

                <ChevronDown
                  size={17}
                  className="pointer-events-none absolute right-3 top-3.5 text-slate-400"
                />
              </div>

              {sheetLoading && (
                <p className="mt-2 flex items-center gap-2 text-xs text-slate-500">
                  <Loader2 size={13} className="animate-spin" />
                  Chargement de la feuille...
                </p>
              )}
            </div>
          )}

          <div className="rounded-2xl border border-slate-200 bg-white p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="font-bold text-slate-900">
                  Structure des données
                </h2>
                <p className="mt-1 text-xs text-slate-500">
                  {columns.length} variables détectées
                </p>
              </div>
            </div>

            <div className="mt-4 flex flex-wrap gap-2">
              {columns.map((column, index) => (
                <span
                  key={`${column}-${index}`}
                  className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-700"
                >
                  {column}
                </span>
              ))}
            </div>
          </div>

          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
            <div className="border-b border-slate-200 p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="font-bold text-slate-900">
                    Exploration des observations
                  </h2>
                  <p className="mt-1 text-xs text-slate-500">
                    Recherchez, filtrez et triez les observations disponibles.
                  </p>
                </div>

                <span className="rounded-lg bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-700">
                  {filteredRows.length.toLocaleString("fr-FR")} résultat(s)
                </span>
              </div>

              <div className="mt-5 grid gap-3 md:grid-cols-[1fr_260px_auto]">
                <div className="relative">
                  <Search
                    size={17}
                    className="absolute left-3 top-3 text-slate-400"
                  />
                  <input
                    type="text"
                    value={search}
                    onChange={(event) => setSearch(event.target.value)}
                    placeholder="Rechercher une valeur..."
                    className="w-full rounded-xl border border-slate-200 py-2.5 pl-10 pr-3 text-sm outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                  />
                </div>

                <div className="relative">
                  <Filter
                    size={16}
                    className="absolute left-3 top-3 text-slate-400"
                  />
                  <select
                    value={selectedColumn}
                    onChange={(event) =>
                      setSelectedColumn(event.target.value)
                    }
                    className="w-full appearance-none rounded-xl border border-slate-200 bg-white py-2.5 pl-10 pr-8 text-sm outline-none focus:border-blue-500"
                  >
                    <option value="">Toutes les variables</option>
                    {columns.map((column) => (
                      <option key={column} value={column}>
                        {column}
                      </option>
                    ))}
                  </select>
                  <ChevronDown
                    size={15}
                    className="pointer-events-none absolute right-3 top-3.5 text-slate-400"
                  />
                </div>

                <button
                  onClick={clearFilters}
                  className="flex items-center justify-center gap-2 rounded-xl border border-slate-200 px-4 py-2.5 text-sm font-medium text-slate-600 transition hover:bg-slate-50"
                >
                  <X size={15} />
                  Réinitialiser
                </button>
              </div>
            </div>

            {dataset.preview.length === 0 ? (
              <p className="p-8 text-center text-sm text-slate-500">
                Aucun aperçu n'est disponible dans les métadonnées reçues.
              </p>
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full min-w-max border-collapse text-left text-xs">
                    <thead>
                      <tr className="bg-slate-50">
                        {columns.map((column) => (
                          <th
                            key={column}
                            className="border-b border-slate-200 px-4 py-3 font-semibold text-slate-600"
                          >
                            <button
                              onClick={() => handleSort(column)}
                              className="flex items-center gap-2 text-left transition hover:text-blue-700"
                              title={`Trier par ${column}`}
                            >
                              <span>{column}</span>
                              {sortColumn === column ? (
                                sortDirection === "asc" ? (
                                  <ArrowUp size={14} />
                                ) : (
                                  <ArrowDown size={14} />
                                )
                              ) : (
                                <ArrowUpDown
                                  size={14}
                                  className="text-slate-300"
                                />
                              )}
                            </button>
                          </th>
                        ))}
                      </tr>
                    </thead>

                    <tbody>
                      {paginatedRows.map((row, index) => (
                        <tr
                          key={`${currentPage}-${index}`}
                          className="transition hover:bg-blue-50/40"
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

                {filteredRows.length === 0 && (
                  <p className="p-8 text-center text-sm text-slate-500">
                    Aucune observation ne correspond à vos critères.
                  </p>
                )}

                <div className="flex flex-col gap-4 border-t border-slate-200 px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
                  <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500">
                    <span>
                      Lignes {startRow} à {endRow} sur{" "}
                      {filteredRows.length}
                    </span>

                    <span className="text-slate-300">|</span>

                    <label className="flex items-center gap-2">
                      Lignes par page
                      <select
                        value={pageSize}
                        onChange={(event) =>
                          setPageSize(Number(event.target.value))
                        }
                        className="rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs outline-none focus:border-blue-500"
                      >
                        <option value={10}>10</option>
                        <option value={25}>25</option>
                        <option value={50}>50</option>
                        <option value={100}>100</option>
                      </select>
                    </label>
                  </div>

                  <div className="flex items-center justify-between gap-3 sm:justify-end">
                    <span className="text-xs text-slate-500">
                      Page {currentPage} / {totalPages}
                    </span>

                    <div className="flex gap-2">
                      <button
                        onClick={() =>
                          setCurrentPage((page) => Math.max(1, page - 1))
                        }
                        disabled={currentPage <= 1}
                        className="rounded-lg border border-slate-200 p-2 text-slate-600 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
                        aria-label="Page précédente"
                      >
                        <ChevronLeft size={17} />
                      </button>

                      <button
                        onClick={() =>
                          setCurrentPage((page) =>
                            Math.min(totalPages, page + 1)
                          )
                        }
                        disabled={currentPage >= totalPages}
                        className="rounded-lg border border-slate-200 p-2 text-slate-600 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
                        aria-label="Page suivante"
                      >
                        <ChevronRight size={17} />
                      </button>
                    </div>
                  </div>
                </div>
              </>
            )}
          </div>

          <p className="text-xs text-slate-400">
            L'exploration et la pagination portent sur les observations
            présentes dans l'aperçu fourni par l'API.
          </p>
        </>
      )}
    </div>
  );
}
