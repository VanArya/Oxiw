import type { Metadata } from "next";
import { ContentGrid } from "@/components/content-grid";
import { EmptyState } from "@/components/empty-state";
import { FilterForm } from "@/components/filter-form";
import { Pagination } from "@/components/pagination";
import { listCatalogItems, getCatalogTaxonomies, CatalogApiError } from "@/lib/catalog-api";
import { getSiteOrigin } from "@/lib/site-url";

const siteOrigin = getSiteOrigin();
export const metadata: Metadata = {
  title: "فیلم‌ها",
  description: "جست‌وجو و فیلتر فیلم‌های منتشرشده در کاتالوگ OXIW.",
  ...(siteOrigin ? { alternates: { canonical: `${siteOrigin}/movies` } } : {})
};

type SearchParams = Promise<Record<string, string | string[] | undefined>>;

function single(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

function safePage(value: string | undefined): number {
  const page = Number(value || "1");
  return Number.isSafeInteger(page) && page > 0 ? page : 1;
}

export default async function MoviesPage({ searchParams }: { searchParams: SearchParams }) {
  const params = await searchParams;
  const q = single(params.q);
  const requestedOrigin = single(params.origin);
  const countryId = single(params.countryId);
  const origin = countryId ? undefined : (requestedOrigin === "iranian" || requestedOrigin === "foreign" ? requestedOrigin : undefined);
  const genreId = single(params.genreId);
  const year = single(params.year);
  const sortValue = single(params.sort);
  const sort = sortValue === "rating_desc" ? sortValue : undefined;
  const page = safePage(single(params.page));
  try {
    const [result, taxonomies] = await Promise.all([
      listCatalogItems({
        kind: "movie", q, origin: origin === "iranian" || origin === "foreign" ? origin : undefined,
        sort,
        countryId: countryId || undefined, genreId: genreId || undefined,
        year: year && /^\d{4}$/.test(year.replace(/[۰-۹]/g, (digit) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit))))
          ? Number(year.replace(/[۰-۹]/g, (digit) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit))))
          : undefined,
        page, pageSize: 24
      }),
      getCatalogTaxonomies().catch(() => ({ country: [], genre: [] }))
    ]);
    return (
      <main className="container">
        <div className="page-heading">
          <span className="eyebrow">کاتالوگ OXIW</span>
          <h1>فیلم‌های سینمایی</h1>
          <p>{new Intl.NumberFormat("fa-IR").format(result.meta.total)} عنوان در نتایج این فهرست</p>
        </div>
        <FilterForm countries={taxonomies.country} genres={taxonomies.genre} initialQuery={q} initialOrigin={origin} initialCountry={countryId} initialGenre={genreId} showYear initialYear={year} initialSort={sort} clearHref="/movies" />
        <ContentGrid items={result.data} emptyTitle="فیلمی با این مشخصات پیدا نشد" />
        <Pagination page={result.meta.page} pageSize={result.meta.pageSize} total={result.meta.total} basePath="/movies" query={{ q, origin, countryId, genreId, year, sort }} />
      </main>
    );
  } catch (error) {
    return (
      <main className="container">
        <div className="page-heading"><h1>فیلم‌های سینمایی</h1></div>
        <EmptyState title="دریافت فهرست فیلم‌ها ناموفق بود" description={error instanceof CatalogApiError ? error.message : "لطفاً کمی بعد دوباره تلاش کن."} />
      </main>
    );
  }
}
