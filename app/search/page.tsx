import type { Metadata } from "next";
import { ContentGrid } from "@/components/content-grid";
import { EmptyState } from "@/components/empty-state";
import { SearchForm } from "@/components/search-form";
import { Pagination } from "@/components/pagination";
import { listCatalogItems, CatalogApiError } from "@/lib/catalog-api";
import type { CatalogKind } from "@/types/catalog";

export const metadata: Metadata = {
  title: "جست‌وجو",
  description: "جست‌وجوی عنوان فیلم و سریال در OXIW.",
  robots: { index: false, follow: true }
};

type SearchParams = Promise<Record<string, string | string[] | undefined>>;
function single(value: string | string[] | undefined): string | undefined { return Array.isArray(value) ? value[0] : value; }
function safePage(value: string | undefined): number {
  const page = Number(value || "1");
  return Number.isSafeInteger(page) && page > 0 ? page : 1;
}

export default async function SearchPage({ searchParams }: { searchParams: SearchParams }) {
  const params = await searchParams;
  const q = single(params.q) || "";
  const category = single(params.category) || "";
  const kindValue = single(params.kind);
  const kind: CatalogKind | undefined = kindValue === "movie" || kindValue === "series" ? kindValue : undefined;
  const page = safePage(single(params.page));

  if (!q.trim() && !category) {
    return (
      <main className="container">
        <div className="page-heading"><h1>جست‌وجوی کاتالوگ</h1><p>عنوان فیلم یا سریال را وارد کن.</p></div>
        <SearchForm />
      </main>
    );
  }

  try {
    const result = await listCatalogItems({
      q: q.trim() || undefined,
      category: category || undefined,
      kind: category ? undefined : kind,
      page,
      pageSize: 24
    });
    return (
      <main className="container">
        <div className="page-heading">
          <span className="eyebrow">{category ? "دسته‌بندی" : "نتایج جست‌وجو"}</span>
          <h1>{category ? `محتوای دسته «${category}»` : `نتیجه برای «${q}»`}</h1>
          <p>{new Intl.NumberFormat("fa-IR").format(result.meta.total)} نتیجه</p>
        </div>
        <SearchForm initialQuery={q} initialCategory={category} initialKind={category ? undefined : kind} />
        <ContentGrid items={result.data} emptyTitle="محتوایی با این مشخصات پیدا نشد" />
        <Pagination page={result.meta.page} pageSize={result.meta.pageSize} total={result.meta.total} basePath="/search" query={{ q: q.trim() || undefined, category: category || undefined, kind: category ? undefined : kind }} />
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
