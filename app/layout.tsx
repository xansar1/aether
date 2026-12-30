import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";

import "@fontsource-variable/anybody/standard.css";
import "@fontsource-variable/instrument-sans";
import "./globals.css";

export const metadata: Metadata = {
  title: "Aether 07",
  description: "Scroll to take a racing car apart, sit in its cockpit and drive it at dusk. A 3D design study.",
};
export const viewport: Viewport = { themeColor: "#d3d8df" };

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
