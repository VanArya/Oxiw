import Link from "next/link";
import { safeHttpsUrl } from "@/lib/safe-url";

export function SiteFooter() {
  const mainBotUrl = safeHttpsUrl(process.env.NEXT_PUBLIC_TELEGRAM_MAIN_BOT_URL);
  const downloadBotUrl = safeHttpsUrl(process.env.NEXT_PUBLIC_TELEGRAM_DOWNLOAD_BOT_URL);
  const contactUrl = safeHttpsUrl(process.env.NEXT_PUBLIC_CONTACT_URL);
  const rawContactEmail = process.env.NEXT_PUBLIC_CONTACT_EMAIL?.trim() || "";
  const contactEmail = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(rawContactEmail) ? rawContactEmail : undefined;

  return (
    <footer className="site-footer">
      <div className="container footer-inner">
        <div className="footer-brand">
          <strong className="footer-logo">OXIW</strong>
          <div>کشف و جست‌وجوی فیلم و سریال</div>
          <small>© {new Date().getFullYear()} OXIW · کلوپ سفید</small>
        </div>
        <nav className="footer-links" aria-label="پیوندهای سایت">
          <Link href="/">صفحه اصلی</Link>
          <Link href="/movies">فیلم‌ها</Link>
          <Link href="/series">سریال‌ها</Link>
          <Link href="/search">جست‌وجو</Link>
          <Link href="/legal/terms">شرایط استفاده</Link>
          <Link href="/legal/privacy">حریم خصوصی</Link>
        </nav>
        <div className="footer-contact">
          <strong>ارتباط</strong>
          {mainBotUrl ? <a href={mainBotUrl} target="_blank" rel="noopener noreferrer">ربات اصلی تلگرام</a> : null}
          {downloadBotUrl ? <a href={downloadBotUrl} target="_blank" rel="noopener noreferrer">ربات دانلود تلگرام</a> : null}
          {contactUrl ? <a href={contactUrl} target="_blank" rel="noopener noreferrer">راه ارتباطی</a> : null}
          {contactEmail ? <a href={`mailto:${contactEmail}`}>{contactEmail}</a> : null}
          {!mainBotUrl && !contactUrl && !contactEmail ? <small>راه ارتباطی رسمی هنوز پیکربندی نشده است.</small> : null}
        </div>
      </div>
    </footer>
  );
}
