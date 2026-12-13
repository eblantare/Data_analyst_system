
"use client";

import { useRef, useState } from "react";
import type { ChangeEvent, DragEvent, KeyboardEvent } from "react";

import {
  UploadCloud,
  FileSpreadsheet,
  FileText,
  CheckCircle2,
  AlertCircle,
  Loader2,
  X,
  Database,
  Rows3,
  Columns3,
  RefreshCw,
  Sheet,
  ChevronDown,
  FileUp,
  HardDrive,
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

interface ImportResult {
  status: string;
  message: string;
  file: {
    original_name: string;
    stored_name: string;
    format: string;
    size_bytes: number;
  };
  dataset: DatasetInfo;
}

export default function ImporterPage() {
  const inputRef = useRef<HTMLInputElement>(null);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [result, setResult] = useState<ImportResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [sheetLoading, setSheetLoading] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState("");

  const formatBytes = (bytes: number) => {
    if (bytes < 1024) return `${bytes} octets`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} Ko`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} Mo`;
  };

  const validateFile = (file: File) => {
    const extension = file.name.split(".").pop()?.toLowerCase();

    if (!["xlsx", "xls", "csv"].includes(extension || "")) {
      setError(
        "Format non autorisé. Sélectionnez un fichier Excel ou CSV."
      );
      return false;
    }

    if (file.size === 0) {
      setError("Le fichier sélectionné est vide.");
      return false;
    }

    if (file.size > 20 * 1024 * 1024) {
      setError("Le fichier dépasse la taille maximale de 20 Mo.");
      return false;
    }

    return true;
  };

  const selectFile = (file: File) => {
    setError("");
    setResult(null);

    if (!validateFile(file)) {
      setSelectedFile(null);
      return;
    }

    setSelectedFile(file);
  };

  const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];

    if (file) selectFile(file);

    event.target.value = "";
  };

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);

    if (loading) return;

    const file = event.dataTransfer.files?.[0];

    if (file) selectFile(file);
  };

  const handleZoneKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      inputRef.current?.click();
    }
  };

  const handleImport = async () => {
    if (!selectedFile || loading) {
      if (!selectedFile) {
        setError("Veuillez sélectionner un fichier avant de continuer.");
      }
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const formData = new FormData();
      formData.append("file", selectedFile);

      const response = await fetch(`${API_URL}/api/import`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Une erreur est survenue pendant l'importation."
        );
      }

      if (!data.dataset || !data.file) {
        throw new Error(
          "La réponse du serveur ne contient pas les informations attendues."
        );
      }

      setResult(data);
      setSelectedFile(null);
    } catch (err) {
      if (err instanceof TypeError) {
        setError(
          "Impossible de joindre le serveur Python. Vérifiez que l'API FastAPI est démarrée."
        );
      } else {
        setError(
          err instanceof Error ? err.message : "Une erreur inattendue est survenue."
        );
      }
    } finally {
      setLoading(false);
    }
  };

  const handleSheetChange = async (
    event: ChangeEvent<HTMLSelectElement>
  ) => {
    const sheetName = event.target.value;

    if (!sheetName || !result || sheetLoading) return;

    setSheetLoading(true);
    setError("");

    try {
      const response = await fetch(`${API_URL}/api/dataset/sheet`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          sheet_name: sheetName,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Impossible de sélectionner le feuillet."
        );
      }

      const updatedDataset = data.dataset
        ? {
            ...result.dataset,
            ...data.dataset,
            preview: data.dataset.preview ?? data.preview ?? [],
          }
        : {
            ...result.dataset,
            ...(data.preview !== undefined
              ? { preview: data.preview }
              : {}),
          };

      setResult((previous) => {
        if (!previous) return previous;

        return {
          ...previous,
          dataset: {
            ...updatedDataset,
            selected_sheet:
              updatedDataset.selected_sheet ?? sheetName,
          },
        };
      });
    } catch (err) {
      if (err instanceof TypeError) {
        setError(
          "Impossible de joindre le serveur Python. Vérifiez que l'API FastAPI est démarrée."
        );
      } else {
        setError(
          err instanceof Error ? err.message : "Une erreur inattendue est survenue."
        );
      }
    } finally {
      setSheetLoading(false);
    }
  };

  const resetImport = () => {
    setSelectedFile(null);
    setResult(null);
    setError("");

    if (inputRef.current) {
      inputRef.current.value = "";
    }
  };

  return (
    <div className="mx-auto max-w-7xl space-y-7">

      {/* EN-TÊTE */}
      <section>
        <div className="mb-2 text-xs font-bold uppercase tracking-[0.18em] text-blue-700">
          Gestion des données
        </div>

        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
          <div>
            <h2 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              Importer des données
            </h2>

            <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-500">
              Importez vos fichiers Excel ou CSV pour les préparer
              au nettoyage, au profilage et aux analyses.
            </p>
          </div>

          <div className="inline-flex w-fit items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs font-semibold text-emerald-700">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            Moteur Python
          </div>
        </div>
      </section>

      {/* FORMATS ACCEPTÉS */}
      <section className="grid gap-4 sm:grid-cols-3">
        <FormatCard
          icon={<FileSpreadsheet size={22} />}
          title="Excel XLSX"
          description="Classeur Excel récent"
          color="emerald"
        />

        <FormatCard
          icon={<FileSpreadsheet size={22} />}
          title="Excel XLS"
          description="Ancien format Excel"
          color="blue"
        />

        <FormatCard
          icon={<FileText size={22} />}
          title="CSV"
          description="Fichier de données"
          color="amber"
        />
      </section>

      {/* ZONE D'IMPORTATION */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
        <div className="mb-6">
          <h3 className="text-base font-bold text-slate-900">
            Sélectionner un fichier
          </h3>
          <p className="mt-1 text-sm text-slate-500">
            Glissez-déposez votre fichier ou parcourez votre ordinateur.
          </p>
        </div>

        <div
          role="button"
          tabIndex={0}
          aria-label="Sélectionner un fichier Excel ou CSV"
          onKeyDown={handleZoneKeyDown}
          onDragOver={(event) => {
            event.preventDefault();
            if (!loading) setDragging(true);
          }}
          onDragLeave={(event) => {
            if (!event.currentTarget.contains(event.relatedTarget as Node)) {
              setDragging(false);
            }
          }}
          onDrop={handleDrop}
          onClick={() => {
            if (!loading) inputRef.current?.click();
          }}
          className={`cursor-pointer rounded-2xl border-2 border-dashed p-7 text-center outline-none transition focus:ring-2 focus:ring-blue-300 sm:p-12 ${
            dragging
              ? "border-blue-500 bg-blue-50"
              : "border-slate-300 bg-slate-50 hover:border-blue-400 hover:bg-blue-50/50"
          } ${loading ? "pointer-events-none opacity-60" : ""}`}
        >
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-blue-100 text-blue-700">
            <UploadCloud size={32} />
          </div>

          <h4 className="mt-5 text-lg font-bold text-slate-800">
            {dragging ? "Déposez votre fichier ici" : "Glissez votre fichier ici"}
          </h4>

          <p className="mt-2 text-sm text-slate-500">
            ou cliquez pour parcourir votre ordinateur
          </p>

          <div className="mt-5 flex flex-wrap justify-center gap-2">
            {["XLSX", "XLS", "CSV"].map((format) => (
              <span
                key={format}
                className="rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-bold text-slate-600"
              >
                {format}
              </span>
            ))}
          </div>

          <p className="mt-4 text-xs text-slate-400">
            Taille maximale : 20 Mo
          </p>

          <input
            ref={inputRef}
            type="file"
            accept=".xlsx,.xls,.csv"
            onChange={handleFileChange}
            disabled={loading}
            className="hidden"
          />
        </div>

        {/* FICHIER SÉLECTIONNÉ */}
        {selectedFile && (
          <div className="mt-5 flex flex-col justify-between gap-4 rounded-xl border border-blue-200 bg-blue-50/60 p-4 sm:flex-row sm:items-center">
            <div className="flex min-w-0 items-center gap-3">
              <div className="rounded-lg bg-white p-3 text-blue-700">
                <FileSpreadsheet size={23} />
              </div>

              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-slate-800">
                  {selectedFile.name}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  {formatBytes(selectedFile.size)}
                </p>
              </div>
            </div>

            <button
              type="button"
              onClick={resetImport}
              disabled={loading}
              className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-600 transition hover:bg-slate-100 disabled:opacity-50"
            >
              <X size={15} />
              Retirer
            </button>
          </div>
        )}

        {/* ERREUR */}
        {error && (
          <div
            role="alert"
            className="mt-5 flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700"
          >
            <AlertCircle size={20} className="mt-0.5 shrink-0" />
            <p>{error}</p>
          </div>
        )}

        {/* BOUTON D'IMPORTATION */}
        <div className="mt-7 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <HardDrive size={15} />
            Traitement assuré par le moteur Python.
          </div>

          <button
            type="button"
            onClick={handleImport}
            disabled={!selectedFile || loading}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-blue-700 px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            {loading ? (
              <>
                <Loader2 size={18} className="animate-spin" />
                Importation en cours...
              </>
            ) : (
              <>
                <UploadCloud size={18} />
                Importer les données
              </>
            )}
          </button>
        </div>
      </section>

      {/* RÉSULTAT DE L'IMPORTATION */}
      {result && (
        <section className="space-y-6">

          {/* CONFIRMATION */}
          <div className="flex flex-col justify-between gap-4 rounded-2xl border border-emerald-200 bg-emerald-50 p-5 sm:flex-row sm:items-center">
            <div className="flex items-start gap-3">
              <CheckCircle2 size={25} className="mt-0.5 shrink-0 text-emerald-600" />

              <div>
                <h3 className="font-bold text-emerald-900">
                  Importation réussie
                </h3>
                <p className="mt-1 text-sm text-emerald-800">
                  {result.message}
                </p>
              </div>
            </div>

            <button
              type="button"
              onClick={resetImport}
              className="inline-flex items-center justify-center gap-2 rounded-lg border border-emerald-200 bg-white px-4 py-2.5 text-xs font-semibold text-emerald-800 transition hover:bg-emerald-100"
            >
              <RefreshCw size={15} />
              Nouvel import
            </button>
          </div>

          {/* SÉLECTION DU FEUILLET */}
          {result.dataset.sheets?.length > 0 && (
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
              <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
                <div className="flex items-start gap-3">
                  <div className="rounded-xl bg-blue-50 p-3 text-blue-700">
                    <Sheet size={22} />
                  </div>

                  <div>
                    <h3 className="font-bold text-slate-900">
                      Feuillet à analyser
                    </h3>
                    <p className="mt-1 text-xs text-slate-500">
                      Choisissez le feuillet Excel à utiliser pour les analyses.
                    </p>
                  </div>
                </div>

                <div className="relative w-full lg:max-w-md">
                  <select
                    value={result.dataset.selected_sheet || ""}
                    onChange={handleSheetChange}
                    disabled={sheetLoading}
                    className="w-full appearance-none rounded-xl border border-slate-300 bg-white px-4 py-3 pr-11 text-sm font-semibold text-slate-700 outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-100 disabled:bg-slate-100"
                  >
                    {result.dataset.sheets.map((sheet) => (
                      <option key={sheet.name} value={sheet.name}>
                        {sheet.name} — {sheet.rows} lignes × {sheet.columns} colonnes
                      </option>
                    ))}
                  </select>

                  <div className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                    {sheetLoading ? (
                      <Loader2 size={18} className="animate-spin" />
                    ) : (
                      <ChevronDown size={18} />
                    )}
                  </div>
                </div>
              </div>

              <div className="mt-5 flex flex-wrap gap-2">
                <InfoPill>
                  Feuillet : {result.dataset.selected_sheet || "Non précisé"}
                </InfoPill>
                <InfoPill>
                  {result.dataset.rows.toLocaleString("fr-FR")} lignes
                </InfoPill>
                <InfoPill>
                  {result.dataset.columns_count.toLocaleString("fr-FR")} colonnes
                </InfoPill>
              </div>
            </div>
          )}

          {/* INDICATEURS DU FICHIER */}
          <div className="grid gap-4 sm:grid-cols-3">
            <ResultCard
              icon={<Database size={20} />}
              label="Observations"
              value={result.dataset.rows.toLocaleString("fr-FR")}
              description="Nombre de lignes"
            />

            <ResultCard
              icon={<Columns3 size={20} />}
              label="Variables"
              value={result.dataset.columns_count.toLocaleString("fr-FR")}
              description="Nombre de colonnes"
            />

            <ResultCard
              icon={<FileSpreadsheet size={20} />}
              label="Format"
              value={result.file.format.toUpperCase()}
              description={formatBytes(result.file.size_bytes)}
            />
          </div>

          {/* APERÇU DES DONNÉES */}
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
            <div className="flex flex-col justify-between gap-2 border-b border-slate-200 p-5 sm:flex-row sm:items-center">
              <div>
                <h3 className="font-bold text-slate-900">
                  Aperçu des données
                </h3>
                <p className="mt-1 text-xs text-slate-500">
                  Premières {result.dataset.preview?.length ?? 0} lignes du feuillet sélectionné.
                </p>
              </div>

              <span className="break-all text-xs text-slate-400">
                {result.file.original_name}
              </span>
            </div>

            {result.dataset.preview?.length > 0 &&
            result.dataset.columns?.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-sm">
                  <thead className="bg-slate-50">
                    <tr>
                      <th className="whitespace-nowrap border-b border-slate-200 px-5 py-3 text-xs font-bold text-slate-500">
                        #
                      </th>

                      {result.dataset.columns.map((column) => (
                        <th
                          key={column}
                          className="whitespace-nowrap border-b border-slate-200 px-5 py-3 text-xs font-bold text-slate-600"
                        >
                          {column}
                        </th>
                      ))}
                    </tr>
                  </thead>

                  <tbody>
                    {result.dataset.preview.map((row, index) => (
                      <tr
                        key={index}
                        className="transition hover:bg-blue-50/40"
                      >
                        <td className="border-b border-slate-100 px-5 py-3 text-xs font-semibold text-slate-400">
                          {index + 1}
                        </td>

                        {result.dataset.columns.map((column) => (
                          <td
                            key={column}
                            className="max-w-xs whitespace-nowrap border-b border-slate-100 px-5 py-3 text-slate-700"
                          >
                            <span className="block truncate">
                              {row[column] === null || row[column] === undefined
                                ? "—"
                                : String(row[column])}
                            </span>
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="p-10 text-center text-sm text-slate-500">
                Aucun aperçu disponible pour ce feuillet.
              </div>
            )}

            <div className="border-t border-slate-200 bg-slate-50 px-5 py-3 text-xs text-slate-500">
              Aperçu limité aux premières lignes. Le feuillet complet contient{" "}
              <strong className="text-slate-700">
                {result.dataset.rows.toLocaleString("fr-FR")}
              </strong>{" "}
              observations.
            </div>
          </div>

          {/* INFORMATIONS TECHNIQUES */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="mb-4 text-sm font-bold text-slate-800">
              Informations techniques
            </h3>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <p className="text-xs text-slate-400">Nom original</p>
                <p className="mt-1 break-all text-sm font-medium text-slate-700">
                  {result.file.original_name}
                </p>
              </div>

              <div>
                <p className="text-xs text-slate-400">Nom du fichier stocké</p>
                <p className="mt-1 break-all font-mono text-xs text-slate-600">
                  {result.file.stored_name}
                </p>
              </div>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}

function FormatCard({
  icon,
  title,
  description,
  color,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
  color: "emerald" | "blue" | "amber";
}) {
  const styles = {
    emerald: "bg-emerald-50 text-emerald-700",
    blue: "bg-blue-50 text-blue-700",
    amber: "bg-amber-50 text-amber-700",
  };

  return (
    <div className="flex items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className={`rounded-xl p-3 ${styles[color]}`}>
        {icon}
      </div>

      <div>
        <p className="text-sm font-bold text-slate-800">{title}</p>
        <p className="mt-1 text-xs text-slate-500">{description}</p>
      </div>
    </div>
  );
}

function InfoPill({ children }: { children: React.ReactNode }) {
  return (
    <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-600">
      {children}
    </span>
  );
}

function ResultCard({
  icon,
  label,
  value,
  description,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
  description: string;
}) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-center gap-2 text-slate-500">
        {icon}
        <span className="text-xs font-bold uppercase tracking-wide">
          {label}
        </span>
      </div>

      <p className="mt-4 text-3xl font-bold tracking-tight text-slate-900">
        {value}
      </p>

      <p className="mt-2 text-xs text-slate-500">{description}</p>
    </div>
  );
}
