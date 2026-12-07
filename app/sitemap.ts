import type { MetadataRoute } from "next";
import { listCatalogItems } from "@/lib/catalog-api";

const PAGE_SIZE = 100;

function getSiteOrigin(): string | null {
  const configured = process.env.NEXT_PUBLIC_SITE_URL;
  if (!configured) return null;

  try {
    const url = new URL(configured);
    if (url.protocol !== "https:" || url.username || url.password || url.search || url.hash) {
      return null;
    }
    if (url.pathname !== "/") return null;
    return url.origin;
  } catch {
    return null;
  }
}

export async function generateSitemaps(): Promise<Array<{ id: number }>> {
  if (!getSiteOrigin()) return [];

  try {
    const firstPage = await listCatalogItems({ page: 1, pageSize: PAGE_SIZE });
    const pageCount = Math.max(1, Math.ceil(firstPage.meta.total / PAGE_SIZE));
    return Array.from({ length: pageCount }, (_, index) => ({ id: index + 1 }));
  } catch {
    // Keep a static sitemap available even when the catalog API is temporarily unavailable.
    return [{ id: 1 }];
  }
}

export default async function sitemap({ id }: { id: number }): Promise<MetadataRoute.Sitemap> {
  const siteOrigin = getSiteOrigin();
  if (!siteOrigin || !Number.isSafeInteger(id) || id < 1) return [];

  const entries: MetadataRoute.Sitemap = [];
  if (id === 1) {
    entries.push(
      { url: siteOrigin, changeFrequency: "daily", priority: 1 },
      { url: `${siteOrigin}/movies`, changeFrequency: "daily", priority: 0.9 },
      { url: `${siteOrigin}/series`, changeFrequency: "daily", priority: 0.9 }
    );
  }

  try {
    const result = await listCatalogItems({ page: id, pageSize: PAGE_SIZE });
    entries.push(
      ...result.data.map((item) => ({
        url: `${siteOrigin}/title/${encodeURIComponent(item.id)}`,
        changeFrequency: "monthly" as const,
        priority: 0.7
      }))
    );
  } catch {
    // A temporary API outage should not prevent the static routes from being indexed.
  }

  return entries;
}
