import type { NextConfig } from "next";

const api = process.env.API_URL ?? "http://127.0.0.1:8000";
const dev = process.env.NODE_ENV !== "production";
const ws = process.env.NEXT_PUBLIC_WS_URL ?? (dev ? "ws://localhost:8000" : "");
const csp = [
  "default-src 'self'", `script-src 'self' 'unsafe-inline'${dev ? " 'unsafe-eval'" : ""}`, "style-src 'self' 'unsafe-inline'", "img-src 'self' data: blob:", "font-src 'self' data:",
  `connect-src 'self' blob: data: ${ws} ${dev ? "ws://localhost:3000" : ""}`, "worker-src 'self' blob:", "object-src 'none'", "base-uri 'self'", "form-action 'self'", "frame-ancestors 'none'",
].join("; ");

const config: NextConfig = {
  output: "standalone",
  distDir: process.env.NEXT_DIST_DIR ?? ".next",
  poweredByHeader: false,
  agentRules: false,
  turbopack: { root: import.meta.dirname },
  experimental: { proxyTimeout: 600_000 },
  rewrites: async () => [{ source: "/api/:path*", destination: `${api}/api/:path*` }],
  headers: async () => [{ source: "/((?!api/).*)", headers: [
    { key: "Content-Security-Policy", value: csp }, { key: "X-Content-Type-Options", value: "nosniff" }, { key: "Referrer-Policy", value: "same-origin" },
    { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" }] }],
};
export default config;
