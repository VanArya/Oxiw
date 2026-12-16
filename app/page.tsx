import type { Metadata } from "next";
import Link from "next/link";
import { SearchForm } from "@/components/search-form";
import { SectionHeading } from "@/components/section-heading";
import { ContentGrid } from "@/components/content-grid";
import { EmptyState } from "@/components/empty-state";
import { listCatalogCategories, listCatalogItems, CatalogApiError } from "@/lib/catalog-api";
import { safeHttpsUrl } from "@/lib/safe-url";
import type { CatalogItem } from "@/types/catalog";
import { getSiteOrigin } from "@/lib/site-url";

const siteOrigin = getSiteOrigin();
export const metadata: Metadata = {
  title: "دنیای فیلم و سریال",
  description: "جست‌وجو، کشف و بررسی فیلم‌ها و سریال‌ها در کاتالوگ OXIW؛ محصول دیجیتال کلوپ سفید.",
  ...(siteOrigin ? { alternates: { canonical: siteOrigin } } : {})
};

function releaseYear(item: CatalogItem): number | undefined {
  return item.releaseYear ?? item.seriesMetadata?.startYear;
}

function newestFirst(items: CatalogItem[]): CatalogItem[] {
  return [...items].sort((a, b) => {
    const yearDifference = (releaseYear(b) ?? -1) - (releaseYear(a) ?? -1);
    if (yearDifference !== 0) return yearDifference;
    return a.title.localeCompare(b.title, "fa");
  }).slice(0, 8);
}

function publicLink(value?: string): string | undefined {
  return safeHttpsUrl(value);
}

const downloadBotUrl = publicLink(process.env.NEXT_PUBLIC_TELEGRAM_DOWNLOAD_BOT_URL);

async function getMainBotUrl(): Promise<string | undefined> {
  const configuredUrl = publicLink(process.env.NEXT_PUBLIC_TELEGRAM_MAIN_BOT_URL);
  if (configuredUrl) return configuredUrl;

  const infoUrl = publicLink(process.env.TELEGRAM_MAIN_BOT_INFO_URL)
    ?? "https://oxiw-telegram-bot.onrender.com/public/bot-info";
  try {
    const response = await fetch(infoUrl, {
      next: { revalidate: 3600 },
      signal: AbortSignal.timeout(6000)
    });
    if (!response.ok) return undefined;
    const payload: unknown = await response.json();
    if (!payload || typeof payload !== "object" || !("username" in payload)) return undefined;
    const username = payload.username;
    if (typeof username !== "string" || !/^[A-Za-z0-9_]{5,32}$/.test(username)) return undefined;
    return `https://t.me/${username}`;
  } catch {
    return undefined;
  }
}
const contactUrl = publicLink(process.env.NEXT_PUBLIC_CONTACT_URL);
const rawContactEmail = process.env.NEXT_PUBLIC_CONTACT_EMAIL?.trim() || "";
const contactEmail = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(rawContactEmail) ? rawContactEmail : undefined;

export default async function HomePage() {
  try {
    const [moviesResult, seriesResult, popularResult, categories, mainBotUrl] = await Promise.all([
      listCatalogItems({ kind: "movie", page: 1, pageSize: 100 }),
      listCatalogItems({ kind: "series", page: 1, pageSize: 100 }),
      listCatalogItems({ sort: "rating_desc", page: 1, pageSize: 8 }),
      listCatalogCategories().catch(() => []),
      getMainBotUrl()
    ]);

    const movies = newestFirst(moviesResult.data);
    const series = newestFirst(seriesResult.data);
    const popular = popularResult.data.slice(0, 8);
    const featured = [...moviesResult.data, ...seriesResult.data]
      .filter((item) => item.suggested)
      .sort((a, b) => (b.rating ?? -1) - (a.rating ?? -1))
      .slice(0, 8);

    return (
      <div className="container home-page">
        <section className="hero">
          <span className="eyebrow">به دنیای OXIW خوش آمدی</span>
          <h1>فیلم بعدی‌ات را<br />هوشمندانه‌تر پیدا کن.</h1>
          <p>در میان فیلم‌ها و سریال‌ها جست‌وجو کن، جزئیات را ببین و انتخاب بعدی‌ات را پیدا کن.</p>
          <SearchForm />
          <div className="hero-links">
            <Link className="section-link" href="/movies">کاوش فیلم‌ها ←</Link>
            <Link className="section-link" href="/series">کاوش سریال‌ها ←</Link>
          </div>
        </section>

        <section className="section home-intro">
          <SectionHeading title="OXIW و کلوپ سفید" description="یک مسیر ساده‌تر برای کشف دنیای فیلم و سریال." />
          <div className="home-intro-grid">
            <article className="home-info-card">
              <span className="eyebrow">OXIW</span>
              <h3>کاتالوگ هوشمند فیلم و سریال</h3>
              <p>OXIW بستری برای جست‌وجو، بررسی مشخصات و کشف محتوای سینمایی و تلویزیونی است؛ اطلاعات هر عنوان در یک کاتالوگ منظم در دسترس قرار می‌گیرد.</p>
              <Link className="section-link" href="/search">جست‌وجو در کاتالوگ ←</Link>
            </article>
            <article className="home-info-card">
              <span className="eyebrow">کلوپ سفید</span>
              <h3>پشتوانه و هویت مجموعه</h3>
              <p>کلوپ سفید با سابقه فعالیت در حوزه فیلم، سریال و محصولات فرهنگی، این تجربه را در قالب خدمات دیجیتال OXIW توسعه می‌دهد.</p>
              <span className="card-meta">OXIW؛ تجربه دیجیتال کلوپ سفید</span>
            </article>
          </div>
        </section>

        {categories.length ? (
          <section className="section">
            <SectionHeading title="دسته‌بندی‌ها" description="برای شروع، یک مسیر انتخاب کن." />
            <div className="category-list">
              {categories.map((category) => (
                <Link className="category-chip" key={category.id} href={`/search?category=${encodeURIComponent(category.slug)}`}>
                  {category.localizedTitle.fa || category.slug}
                  <span aria-hidden="true">←</span>
                </Link>
              ))}
            </div>
          </section>
        ) : null}

        {popular.length ? (
          <section className="section">
            <SectionHeading title="محبوب‌ترین محتواها" description="مرتب‌شده بر اساس امتیاز ثبت‌شده در کاتالوگ؛ این رتبه‌بندی آمار بازدید نیست." />
            <ContentGrid items={popular} />
          </section>
        ) : null}

        {featured.length ? (
          <section className="section">
            <SectionHeading title="پیشنهادهای منتخب" description="عنوان‌هایی که در کاتالوگ برای پیشنهاد انتخاب شده‌اند." />
            <ContentGrid items={featured} />
          </section>
        ) : null}

        <section className="section">
          <SectionHeading title="جدیدترین فیلم‌ها" description="مرتب‌شده بر اساس سال انتشار ثبت‌شده." href="/movies" />
          <ContentGrid items={movies} emptyTitle="فیلمی در کاتالوگ ثبت نشده است" />
        </section>

        <section className="section">
          <SectionHeading title="جدیدترین سریال‌ها" description="مرتب‌شده بر اساس سال شروع سریال." href="/series" />
          <ContentGrid items={series} emptyTitle="سریالی در کاتالوگ ثبت نشده است" />
        </section>

        <section className="section">
          <SectionHeading title="ربات‌های تلگرام OXIW" description="برای استفاده از خدمات و پیگیری درخواست‌ها، از ربات متناسب با نیازت استفاده کن." />
          <div className="bot-grid">
            <article className="bot-card">
              <span className="bot-icon" aria-hidden="true">✦</span>
              <h3>ربات اصلی OXIW</h3>
              <p>دریافت راهنمای خدمات، جست‌وجو و ثبت درخواست دانلود از مسیر اصلی OXIW.</p>
              {mainBotUrl ? (
                <a className="button button-primary" href={mainBotUrl} target="_blank" rel="noopener noreferrer">ورود به ربات اصلی</a>
              ) : (
                <span className="button button-unavailable" aria-disabled="true">لینک ربات تنظیم نشده</span>
              )}
            </article>
            <article className="bot-card">
              <span className="bot-icon" aria-hidden="true">⇩</span>
              <h3>ربات دانلود OXIW</h3>
              <p>دریافت فایل پس از ثبت درخواست و دریافت لینک معتبر از ربات اصلی.</p>
              {downloadBotUrl ? (
                <a className="button button-primary" href={downloadBotUrl} target="_blank" rel="noopener noreferrer">ورود به ربات دانلود</a>
              ) : (
                <span className="button button-unavailable" aria-disabled="true">لینک ربات تنظیم نشده</span>
              )}
            </article>
          </div>
        </section>

        <section className="section contact-panel">
          <div>
            <span className="eyebrow">ارتباط با ما</span>
            <h2>پیشنهاد یا پرسشی داری؟</h2>
            <p>برای ارتباط با تیم OXIW از راه ارتباطی رسمی زیر استفاده کن.</p>
          </div>
          <div className="contact-actions">
            {contactUrl ? <a className="button" href={contactUrl} target="_blank" rel="noopener noreferrer">صفحه ارتباط با ما</a> : null}
            {contactEmail ? <a className="button" href={`mailto:${contactEmail}`}>{contactEmail}</a> : null}
            {!contactUrl && !contactEmail ? <span className="card-meta">اطلاعات تماس رسمی هنوز در تنظیمات سایت ثبت نشده است.</span> : null}
          </div>
        </section>
      </div>
    );
  } catch (error) {
    const message = error instanceof CatalogApiError
      ? "در حال حاضر دریافت اطلاعات کاتالوگ ممکن نیست. کمی بعد دوباره تلاش کن."
      : "بارگذاری صفحه با مشکل روبه‌رو شد.";
    return (
      <div className="container">
        <section className="hero">
          <span className="eyebrow">OXIW</span>
          <h1>دنیای فیلم و سریال</h1>
          <p>جست‌وجو و کشف محتوای موردعلاقه‌ات.</p>
          <SearchForm />
        </section>
        <EmptyState title="اتصال به کاتالوگ برقرار نشد" description={message} />
      </div>
    );
  }
}
