import type { Metadata } from "next";
import "./globals.css";
import "./product-fixes.css";

export const metadata: Metadata = {
  title: "The Lenny Growth Assistant",
  description: "Grounded product and growth intelligence from Lenny's Podcast transcripts.",
  icons: {
    icon: "/favicon.svg",
    shortcut: "/favicon.svg",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
