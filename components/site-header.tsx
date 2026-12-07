import Link from "next/link";
import { SearchForm } from "@/components/search-form";

export function SiteHeader() {
  return (
    <header className="site-header">
      <div className="container header-inner">
        <Link href="/" className="brand" aria-label="صفحه اصلی OXIW">
          <span className="brand-mark">OX</span>
          <span>
            <span className="brand-name">OXIW</span>
            <span className="brand-tagline">دنیای فیلم و سریال</span>
          </span>
        </Link>

        <nav className="main-nav" aria-label="ناوبری اصلی">
          <Link href="/">خانه</Link>
          <Link href="/movies">فیلم‌ها</Link>
          <Link href="/series">سریال‌ها</Link>
          <Link href="/favorites">علاقه‌مندی‌ها</Link>
        </nav>

        <div className="header-actions">
          <Link className="button" href="/account">حساب کاربری</Link>
        </div>
      </div>
      <div className="container" style={{ paddingBottom: 12 }}>
        <SearchForm compact />
      </div>
    </header>
  );
}
