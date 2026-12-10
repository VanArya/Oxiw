import type { Metadata } from "next";
import "./globals.css";
import { SiteHeader } from "@/components/site-header";
import { SiteFooter } from "@/components/site-footer";
import { getSiteOrigin } from "@/lib/site-url";

const siteOrigin = getSiteOrigin();
const openGraphImage = "/og-image.png";

export const metadata: Metadata = {
  ...(siteOrigin ? { metadataBase: new URL(siteOrigin) } : {}),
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
    locale: "fa_IR",
    images: [
      {
        url: openGraphImage,
        width: 1200,
        height: 630,
        type: "image/png",
        alt: "OXIW | دنیای فیلم و سریال"
      }
    ]
  },
  twitter: {
    card: "summary_large_image",
    title: "OXIW | دنیای فیلم و سریال",
    description: "جست‌وجو و کشف فیلم‌ها و سریال‌ها.",
    images: [openGraphImage]
  }
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="fa" dir="rtl">
      <body>
        <a className="skip-link" href="#main-content">رفتن به محتوای اصلی</a>
        <SiteHeader />
        <main id="main-content" tabIndex={-1}>
          {children}
        </main>
        <SiteFooter />
      </body>
    </html>
  );
}
