"use client";

import { useState } from "react";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

type ReportLinks = {
  word?: string;
  pdf?: string;
  excel?: string;
};

export default function RapportsPage() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [reports, setReports] = useState<ReportLinks>({});

  async function generateReports() {
    setLoading(true);
    setError("");
    setMessage("");
    setReports({});

    try {
      const response = await fetch(
        `${API_URL}/api/reports/generate`,
        { method: "POST" }
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(
          result.detail || "Impossible de générer les rapports."
        );
      }

      setReports(result.reports || {});
      setMessage(result.message || "Rapports générés avec succès.");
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

  const formats = [
    {
      key: "word" as const,
      title: "Rapport Word",
      description: "Document modifiable pour vos analyses et présentations.",
      extension: "DOCX",
    },
    {
      key: "pdf" as const,
      title: "Rapport PDF",
      description: "Document prêt à être partagé ou imprimé.",
      extension: "PDF",
    },
    {
      key: "excel" as const,
      title: "Rapport Excel",
      description: "Tableaux, statistiques et feuilles d'analyse.",
      extension: "XLSX",
    },
  ];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-800">
          Génération des rapports
        </h1>
        <p className="mt-2 text-sm text-slate-500">
          Produisez des rapports professionnels à partir du jeu de
          données actif.
        </p>
      </div>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <h2 className="text-lg font-semibold text-slate-800">
              Rapports d'analyse
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              La génération produit automatiquement les trois formats.
            </p>
          </div>

          <button
            onClick={generateReports}
            disabled={loading}
            className="rounded-lg bg-blue-700 px-6 py-3 text-sm font-semibold text-white transition hover:bg-blue-800 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? "Génération en cours..." : "Générer les rapports"}
          </button>
        </div>

        {error && (
          <div className="mt-5 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        {message && (
          <div className="mt-5 rounded-lg border border-green-200 bg-green-50 p-4 text-sm text-green-700">
            {message}
          </div>
        )}
      </section>

      <section>
        <h2 className="mb-4 text-lg font-semibold text-slate-800">
          Formats disponibles
        </h2>

        <div className="grid gap-5 md:grid-cols-3">
          {formats.map((format) => {
            const link = reports[format.key];

            return (
              <div
                key={format.key}
                className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
              >
                <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-blue-50 text-sm font-bold text-blue-700">
                  {format.extension}
                </div>

                <h3 className="font-semibold text-slate-800">
                  {format.title}
                </h3>

                <p className="mt-2 min-h-12 text-sm text-slate-500">
                  {format.description}
                </p>

                {link ? (
                  <a
                    href={`${API_URL}${link}`}
                    className="mt-5 inline-flex rounded-lg bg-slate-800 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-700"
                  >
                    Télécharger
                  </a>
                ) : (
                  <p className="mt-5 text-xs text-slate-400">
                    En attente de génération
                  </p>
                )}
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}