export default {
  ...(process.env.WHENLY_STANDALONE === "1" ? { output: "standalone" } : {}),
  devIndicators: false,
  poweredByHeader: false,
  async rewrites() {
    if (process.env.VERCEL === "1") return [];
    return [
      {
        source: "/api/:path*",
        destination:
          (process.env.API_ORIGIN || "http://127.0.0.1:8317") + "/api/:path*",
      },
    ];
  },
};
