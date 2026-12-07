import type { Metadata } from "next";
import { ContentGrid } from "@/components/content-grid";
import { EmptyState } from "@/components/empty-state";
import { SearchForm } from "@/components/search-form";
import { listCatalogItems, CatalogApiError } from "@/lib/catalog-api";
import type { CatalogKind } from "@/types/catalog";

export const metadata: Metadata = {
  title: "جست‌وجو",
  description: "جست‌وجوی عنوان فیلم و سریال در OXIW.",
  robots: { index: false, follow: true }
};

type SearchParams = Promise<Record<string, string | string[] | undefined>>;
function single(value: string | string[] | undefined): string | undefined { return Array.isArray(value) ? value[0] : value; }

export default async function SearchPage({ searchParams }: { searchParams: SearchParams }) {
  const params = await searchParams;
  const q = single(params.q) || "";
  const kindValue = single(params.kind);
  const kind: CatalogKind | undefined = kindValue === "movie" || kindValue === "series" ? kindValue : undefined;

  if (!q.trim()) {
    return (
      <main className="container">
        <div className="page-heading"><h1>جست‌وجوی کاتالوگ</h1><p>عنوان فیلم یا سریال را وارد کن.</p></div>
        <SearchForm />
      </main>
    );
  }

  try {
    const result = await listCatalogItems({ q, kind, page: 1, pageSize: 50 });
    return (
      <main className="container">
        <div className="page-heading">
          <span className="eyebrow">نتایج جست‌وجو</span>
          <h1>نتیجه برای «{q}»</h1>
          <p>{new Intl.NumberFormat("fa-IR").format(result.meta.total)} نتیجه</p>
        </div>
        <SearchForm initialQuery={q} />
        <ContentGrid items={result.data} emptyTitle="نتیجه‌ای برای این عبارت پیدا نشد" />
      </main>
    );
  } catch (error) {
    return (
      <main className="container">
        <div className="page-heading"><h1>نتایج جست‌وجو</h1></div>
        <SearchForm initialQuery={q} />
        <EmptyState title="جست‌وجو انجام نشد" description={error instanceof CatalogApiError ? error.message : "لطفاً کمی بعد دوباره تلاش کن."} />
      </main>
    );
  }
}
