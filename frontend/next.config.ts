import type { NextConfig } from "next";

// The browser calls same-origin /api/*; this server forwards it to the FastAPI
// backend. That way only port 3000 needs to be shared (e.g. a VS Code port forward).
const BACKEND = process.env.BACKEND_INTERNAL_URL || "http://localhost:8000";

const nextConfig: NextConfig = {
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${BACKEND}/api/:path*` }];
  },
  experimental: {
    proxyTimeout: 600_000, // video analysis on CPU can exceed the 30 s default
    proxyClientMaxBodySize: "500mb", // default 10 MB silently truncates video uploads
  },
};

export default nextConfig;
