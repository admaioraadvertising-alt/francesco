/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Needed so the Next.js dev server accepts requests from 127.0.0.1 as
  // well as localhost (dev/testing convenience only — irrelevant in a
  // production build, which doesn't apply this dev-server safety check).
  allowedDevOrigins: ["127.0.0.1", "localhost"],
};

export default nextConfig;
