import type { CatalogItem } from "@/types/catalog";
import { ContentCard } from "@/components/content-card";
import { EmptyState } from "@/components/empty-state";

export function ContentGrid({ items, emptyTitle = "محتوایی پیدا نشد" }: { items: CatalogItem[]; emptyTitle?: string }) {
  if (!items.length) return <EmptyState title={emptyTitle} description="بعداً دوباره سر بزن؛ فهرست محتوا به‌روزرسانی می‌شود." />;
  return (
    <div className="content-grid">
      {items.map((item) => <ContentCard key={item.id} item={item} />)}
    </div>
  );
}
