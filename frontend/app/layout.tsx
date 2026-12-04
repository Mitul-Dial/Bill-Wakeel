import type { Metadata } from "next";
import { Plus_Jakarta_Sans, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { Navbar } from "@/components/Navbar";
import { StatusBanner } from "@/components/StatusBanner";
import { Footer } from "@/components/Footer";

const sans = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

const mono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Bill Wakeel — Electricity Bill Verification & Consumer Protection",
  description:
    "AI-powered Pakistani electricity bill investigation, deterministic tariff auditing, and evidence-backed complaint generation.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${sans.variable} ${mono.variable}`}>
      <body className="min-h-screen flex flex-col font-sans">
        <Navbar />
        <StatusBanner />
        <main className="flex-1">{children}</main>
        <Footer />
      </body>
    </html>
  );
}
