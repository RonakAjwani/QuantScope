import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Vercel handles the build output natively.
  // For Docker/Railway self-hosting, set output: "standalone" via env or override.
  output: process.env.NEXT_OUTPUT_MODE === "standalone" ? "standalone" : undefined,
};

export default nextConfig;
