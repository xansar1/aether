
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AETHER — Beyond Limits",
  description:
    "A new dimension of electric performance. Discover AETHER Concept 001.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
