import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="container footer-inner">
        <div>
          <strong style={{ color: "var(--gold)", letterSpacing: 2 }}>OXIW</strong>
          <div>کشف و جست‌وجوی فیلم و سریال</div>
          <small>© {new Date().getFullYear()} OXIW</small>
        </div>
        <nav className="footer-links" aria-label="پیوندهای پایانی">
          <Link href="/movies">فیلم‌ها</Link>
          <Link href="/series">سریال‌ها</Link>
          <Link href="/legal/terms">شرایط استفاده</Link>
          <Link href="/legal/privacy">حریم خصوصی</Link>
        </nav>
      </div>
    </footer>
  );
}
