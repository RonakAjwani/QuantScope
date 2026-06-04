import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Vercel handles the build output natively.
  // For Docker self-hosting, set NEXT_OUTPUT_MODE=standalone to emit a standalone build.
  output: process.env.NEXT_OUTPUT_MODE === "standalone" ? "standalone" : undefined,
};

export default nextConfig;
