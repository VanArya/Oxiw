import Link from "next/link";
import type { CatalogItem } from "@/types/catalog";

function yearLabel(item: CatalogItem): string | null {
  const year = item.releaseYear ?? item.seriesMetadata?.startYear;
  return typeof year === "number" ? new Intl.NumberFormat("fa-IR").format(year) : null;
}

export function ContentCard({ item }: { item: CatalogItem }) {
  const href = `/title/${encodeURIComponent(item.id)}`;
  const year = yearLabel(item);
  return (
    <article className="content-card">
      <Link href={href} aria-label={`مشاهده ${item.title}`}>
        <div className="poster-wrap">
          {item.posterUrl ? (
            // Catalog poster URLs are public remote assets; plain img avoids requiring an unsafe host allowlist.
            // eslint-disable-next-line @next/next/no-img-element
            <img src={item.posterUrl} alt={`پوستر ${item.title}`} loading="lazy" decoding="async" />
          ) : (
            <div className="poster-fallback">OXIW</div>
          )}
          <span className="poster-kind">{item.kind === "movie" ? "فیلم" : "سریال"}</span>
          {typeof item.rating === "number" ? (
            <span className="poster-rating">★ {item.rating.toFixed(1)}</span>
          ) : null}
        </div>
        <h3 className="card-title">{item.title}</h3>
        <div className="card-meta">
          {[year, item.countries?.map((country) => country.labelFa).join("، ")].filter(Boolean).join(" · ") || "اطلاعات تکمیلی"}
        </div>
      </Link>
    </article>
  );
}
