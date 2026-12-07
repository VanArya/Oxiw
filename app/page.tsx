import type { Metadata } from "next";
import Link from "next/link";
import { SearchForm } from "@/components/search-form";
import { SectionHeading } from "@/components/section-heading";
import { ContentGrid } from "@/components/content-grid";
import { EmptyState } from "@/components/empty-state";
import { listCatalogCategories, listCatalogItems, CatalogApiError } from "@/lib/catalog-api";
import { getSiteOrigin } from "@/lib/site-url";

const siteOrigin = getSiteOrigin();
export const metadata: Metadata = {
  title: "دنیای فیلم و سریال",
  description: "جست‌وجو، کشف و بررسی فیلم‌ها و سریال‌ها در کاتالوگ OXIW.",
  ...(siteOrigin ? { alternates: { canonical: siteOrigin } } : {})
};

export default async function HomePage() {
  try {
    const [movies, series, categories] = await Promise.all([
      listCatalogItems({ kind: "movie", page: 1, pageSize: 8 }),
      listCatalogItems({ kind: "series", page: 1, pageSize: 8 }),
      listCatalogCategories().catch(() => [])
    ]);
    const featured = [...movies.data, ...series.data].filter((item) => item.suggested).slice(0, 8);

    return (
      <main className="container">
        <section className="hero">
          <span className="eyebrow">به دنیای OXIW خوش آمدی</span>
          <h1>فیلم بعدی‌ات را<br />هوشمندانه‌تر پیدا کن.</h1>
          <p>در میان فیلم‌ها و سریال‌ها جست‌وجو کن، جزئیات را ببین و انتخاب بعدی‌ات را پیدا کن.</p>
          <SearchForm />
        </section>

        {categories.length ? (
          <section className="section">
            <SectionHeading title="دسته‌بندی‌ها" description="برای شروع، یک مسیر انتخاب کن." />
            <div className="footer-links">
              {categories.map((category) => (
                <Link className="button" key={category.id} href={`/search?category=${encodeURIComponent(category.slug)}`}>
                  {category.localizedTitle.fa || category.slug}
                </Link>
              ))}
            </div>
          </section>
        ) : null}

        {featured.length ? (
          <section className="section">
            <SectionHeading title="پیشنهادهای منتخب" description="محتواهایی که برای پیشنهاد انتخاب شده‌اند." />
            <ContentGrid items={featured} />
          </section>
        ) : null}

        <section className="section">
          <SectionHeading title="فیلم‌های سینمایی" description="فیلم‌های منتشرشده در کاتالوگ." href="/movies" />
          <ContentGrid items={movies.data} />
        </section>

        <section className="section">
          <SectionHeading title="دنیای سریال‌ها" description="سریال‌ها و مجموعه‌های منتشرشده." href="/series" />
          <ContentGrid items={series.data} />
        </section>

        <section className="notice">
          <strong>دانلود از طریق تلگرام</strong>
          <p style={{ margin: "5px 0 0" }}>برای استفاده از خدمات دانلود، مسیر رسمی ربات OXIW را دنبال کن. اتصال حساب و کیف پول در این نسخه وب هنوز فعال نشده است.</p>
          <Link className="section-link" href="/account">اطلاعات حساب کاربری ←</Link>
        </section>
      </main>
    );
  } catch (error) {
    const message = error instanceof CatalogApiError
      ? "در حال حاضر دریافت اطلاعات کاتالوگ ممکن نیست. کمی بعد دوباره تلاش کن."
      : "بارگذاری صفحه با مشکل روبه‌رو شد.";
    return (
      <main className="container">
        <section className="hero">
          <span className="eyebrow">OXIW</span>
          <h1>دنیای فیلم و سریال</h1>
          <p>جست‌وجو و کشف محتوای موردعلاقه‌ات.</p>
          <SearchForm />
        </section>
        <EmptyState title="اتصال به کاتالوگ برقرار نشد" description={message} />
      </main>
    );
  }
}
