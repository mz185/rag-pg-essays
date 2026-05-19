import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Ask Paul Graham",
  description: "Ask questions grounded in Paul Graham's essays",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}