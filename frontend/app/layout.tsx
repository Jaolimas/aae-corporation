import type { Metadata, Viewport } from "next";
import { ToastProvider } from "@/components/ui";
import "./globals.css";

export const metadata: Metadata = { title: { default: "AAE Corporation", template: "%s | AAE Corporation" }, description: "Plataforma de arquitetura e engenharia residencial da AAE Corporation.", robots: { index: false, follow: false } };
export const viewport: Viewport = { themeColor: [{ media: "(prefers-color-scheme: light)", color: "#f2f2f7" }, { media: "(prefers-color-scheme: dark)", color: "#000000" }], viewportFit: "cover", width: "device-width", initialScale: 1 };

export default function Root({ children }: { children: React.ReactNode }) {
  return <html lang="pt-BR"><body className="min-h-dvh"><ToastProvider>{children}</ToastProvider></body></html>;
}
