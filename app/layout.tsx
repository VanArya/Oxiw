import type { Metadata } from "next";
import "./globals.css";
import { SiteHeader } from "@/components/site-header";
import { SiteFooter } from "@/components/site-footer";

const siteUrl = process.env.NEXT_PUBLIC_SITE_URL?.replace(/\/+$/, "");

export const metadata: Metadata = {
  ...(siteUrl ? { metadataBase: new URL(siteUrl), alternates: { canonical: "/" } } : {}),
  icons: { icon: "/favicon.svg" },
  title: {
    default: "OXIW | دنیای فیلم و سریال",
    template: "%s | OXIW"
  },
  description: "جست‌وجو، کشف و بررسی فیلم‌ها و سریال‌ها در کاتالوگ OXIW.",
  applicationName: "OXIW",
  openGraph: {
    title: "OXIW | دنیای فیلم و سریال",
    description: "جست‌وجو و کشف فیلم‌ها و سریال‌ها.",
    type: "website",
    locale: "fa_IR"
  },
  twitter: {
    card: "summary_large_image",
    title: "OXIW | دنیای فیلم و سریال",
    description: "جست‌وجو و کشف فیلم‌ها و سریال‌ها."
  }
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="fa" dir="rtl">
      <body>
        <SiteHeader />
        {children}
        <SiteFooter />
      </body>
    </html>
  );
}
