import type { MetadataRoute } from "next";
import { listCatalogItems } from "@/lib/catalog-api";
import { getSiteOrigin } from "@/lib/site-url";

const PAGE_SIZE = 100;

function toSitemapEntries(
  items: Awaited<ReturnType<typeof listCatalogItems>>["data"],
  siteOrigin: string
): MetadataRoute.Sitemap {
  return items.map((item) => ({
    url: `${siteOrigin}/title/${encodeURIComponent(item.id)}`,
    changeFrequency: "monthly",
    priority: 0.7
  }));
}

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const siteOrigin = getSiteOrigin();
  if (!siteOrigin) return [];

  const entries: MetadataRoute.Sitemap = [
    { url: siteOrigin, changeFrequency: "daily", priority: 1 },
    { url: `${siteOrigin}/movies`, changeFrequency: "daily", priority: 0.9 },
    { url: `${siteOrigin}/series`, changeFrequency: "daily", priority: 0.9 }
  ];

  try {
    const firstPage = await listCatalogItems({ page: 1, pageSize: PAGE_SIZE });
    entries.push(...toSitemapEntries(firstPage.data, siteOrigin));

    const pageSize = firstPage.meta.pageSize || PAGE_SIZE;
    const pageCount = Math.ceil(firstPage.meta.total / pageSize);
    const remainingPages = await Promise.allSettled(
      Array.from({ length: Math.max(0, pageCount - 1) }, (_, index) =>
        listCatalogItems({ page: index + 2, pageSize })
      )
    );

    for (const result of remainingPages) {
      if (result.status === "fulfilled") {
        entries.push(...toSitemapEntries(result.value.data, siteOrigin));
      }
    }
  } catch {
    // Keep the main site routes available when the catalog API is temporarily unavailable.
  }

  return entries;
}
