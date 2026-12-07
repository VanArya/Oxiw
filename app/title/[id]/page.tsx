import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { getCatalogItem, CatalogApiError } from "@/lib/catalog-api";
import { safeHttpsUrl } from "@/lib/safe-url";
import { getSiteOrigin } from "@/lib/site-url";

type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  try {
    const item = await getCatalogItem(id);
    if (!item) return { title: "محتوا پیدا نشد" };
    const posterUrl = safeHttpsUrl(item.posterUrl);
    const siteOrigin = getSiteOrigin();
    return {
      title: item.title,
      ...(siteOrigin ? { alternates: { canonical: `${siteOrigin}/title/${encodeURIComponent(item.id)}` } } : {}),
      description: item.summary?.slice(0, 155) || `اطلاعات و جزئیات ${item.title} در OXIW.`,
      openGraph: {
        title: item.title,
        description: item.summary?.slice(0, 155) || "جزئیات محتوا در OXIW.",
        images: posterUrl ? [posterUrl] : []
      }
    };
  } catch {
    return { title: "جزئیات محتوا" };
  }
}

export default async function TitlePage({ params }: Props) {
  const { id } = await params;
  let item;
  try {
    item = await getCatalogItem(id);
  } catch (error) {
    return (
      <main className="container">
        <div className="empty-state">
          <strong>دریافت جزئیات محتوا ممکن نشد</strong>
          <span>{error instanceof CatalogApiError ? error.message : "لطفاً کمی بعد دوباره تلاش کن."}</span>
        </div>
      </main>
    );
  }
  if (!item) notFound();

  const year = item.releaseYear ?? item.seriesMetadata?.startYear;
  const posterUrl = safeHttpsUrl(item.posterUrl);
  const trailerUrl = safeHttpsUrl(item.trailerUrl);
  return (
    <main className="container">
      <div className="detail-layout">
        <div className="detail-poster">
          {posterUrl ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={posterUrl} alt={`پوستر ${item.title}`} referrerPolicy="no-referrer" />
          ) : <div className="poster-fallback" style={{ minHeight: 360 }}>OXIW</div>}
        </div>
        <article className="detail-content">
          <span className="eyebrow">{item.kind === "movie" ? "فیلم سینمایی" : "سریال"}</span>
          <h1>{item.title}</h1>
          <div className="detail-facts">
            {year ? <span className="fact-chip">{new Intl.NumberFormat("fa-IR").format(year)}</span> : null}
            {item.rating !== undefined ? <span className="fact-chip">امتیاز {item.rating.toFixed(1)}</span> : null}
            {item.countries?.map((country) => <span className="fact-chip" key={country.id}>{country.labelFa}</span>)}
            {item.genres?.map((genre) => <span className="fact-chip" key={genre.id}>{genre.labelFa}</span>)}
            {item.language ? <span className="fact-chip">{item.language}</span> : null}
          </div>
          {item.summary ? <p className="detail-summary">{item.summary}</p> : <p className="detail-summary">خلاصه داستان برای این محتوا ثبت نشده است.</p>}
          {item.actors ? <p><strong>بازیگران: </strong>{item.actors}</p> : null}
          {item.seriesMetadata?.seasonsAndEpisodes ? <p><strong>فصل و قسمت: </strong>{item.seriesMetadata.seasonsAndEpisodes}</p> : null}
          {trailerUrl ? <a className="button" href={trailerUrl} target="_blank" rel="noopener noreferrer">مشاهده تریلر</a> : null}
          <div className="notice">
            <strong>مسیر دانلود</strong>
            <p style={{ margin: "5px 0" }}>در این نسخه، دریافت فایل از طریق ربات رسمی انجام می‌شود. اتصال خرید و کیف پول وب تا تأیید هویت مشترک فعال نخواهد شد.</p>
            <Link href="/account" className="section-link">اطلاعات حساب کاربری ←</Link>
          </div>
        </article>
      </div>
    </main>
  );
}
