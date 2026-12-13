
import type { Metadata } from "next";
import "./globals.css";

import Sidebar from "@/components/Sidebar";
import Header from "@/components/Header";

export const metadata: Metadata = {
  title: "Data Analytics Engine",
  description:
    "Plateforme professionnelle d'analyse, de traitement et de visualisation de données",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fr">
      <body className="min-h-screen bg-slate-100 text-slate-900 antialiased">
        <Sidebar />

        <div className="min-h-screen lg:ml-72">
          <Header />

          <main className="mx-auto w-full max-w-[1800px] p-4 sm:p-6 lg:p-8">
            {children}
          </main>

          <footer className="border-t border-slate-200 bg-white px-6 py-4 text-center text-xs text-slate-500">
            Data Analytics Engine · Plateforme d'analyse de données
          </footer>
        </div>
      </body>
    </html>
  );
}
