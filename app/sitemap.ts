import type { MetadataRoute } from "next";
import { listCatalogItems } from "@/lib/catalog-api";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL?.replace(/\/+$/, "");
  if (!siteUrl) return [];

  const staticEntries: MetadataRoute.Sitemap = [
    { url: siteUrl, changeFrequency: "daily", priority: 1 },
    { url: `${siteUrl}/movies`, changeFrequency: "daily", priority: 0.9 },
    { url: `${siteUrl}/series`, changeFrequency: "daily", priority: 0.9 }
  ];

  try {
    const pageSize = 100;
    const firstPage = await listCatalogItems({ page: 1, pageSize });
    const pageCount = Math.min(100, Math.ceil(firstPage.meta.total / pageSize));
    const remainingPages = await Promise.all(
      Array.from({ length: Math.max(0, pageCount - 1) }, (_, index) =>
        listCatalogItems({ page: index + 2, pageSize })
      )
    );
    const items = [firstPage, ...remainingPages].flatMap((page) => page.data);
    const uniqueItems = new Map(items.map((item) => [item.id, item]));

    return [
      ...staticEntries,
      ...Array.from(uniqueItems.values(), (item) => ({
        url: `${siteUrl}/title/${encodeURIComponent(item.id)}`,
        changeFrequency: "weekly" as const,
        priority: 0.6
      }))
    ];
  } catch {
    return staticEntries;
  }
}
