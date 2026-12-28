import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  title: "LabelLens — AI-Powered Food Label Analyzer",
  description:
    "Upload a food label and understand its ingredients, nutritional value, and what each serving means for you.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={inter.variable}>
      <body className="min-h-screen bg-[#FAF8F4] font-sans text-[#18221B] antialiased">
        {children}
      </body>
    </html>
  );
}
