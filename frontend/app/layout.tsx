import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Job Application Assistant",
  description: "AI-assisted resume tailoring and application tracking",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-slate-950 text-slate-100 min-h-screen">{children}</body>
    </html>
  );
}
