import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Toeic Bird",
  description: "Personalized TOEIC learning assistant",
  icons: {
    icon: "/icons/toucan.png",
    apple: "/icons/toucan.png",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="vi" suppressHydrationWarning>
      <body>{children}</body>
    </html>
  );
}
