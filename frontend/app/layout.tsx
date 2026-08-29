import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AMA Researcher",
  description: "AI research agent for businesses, markets, competitors and marketing opportunities.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
