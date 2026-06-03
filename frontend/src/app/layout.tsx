import type { Metadata } from "next";
import "./globals.css";
import AppShellWrapper from "@/components/AppShellWrapper";

export const metadata: Metadata = {
  title: "QuantScope — Stock Research Workstation",
  description:
    "Research-grade single-ticker analysis platform. Backtest strategy ideas on historical data, compare peers, and interpret results with honest risk metrics.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <AppShellWrapper>{children}</AppShellWrapper>
      </body>
    </html>
  );
}
