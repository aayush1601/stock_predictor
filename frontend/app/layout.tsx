import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Agentic AI Equity Research — NSE/BSE",
  description:
    "Multi-agent AI equity research for NSE/BSE: explainable probability of outperforming the NIFTY 50.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body>{children}</body>
    </html>
  );
}
