import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "VISION-X | Robotics Control Dashboard",
  description:
    "VISION-X vision-guided 4-servo robotic arm platform — Next.js Robotics Dashboard.",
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
