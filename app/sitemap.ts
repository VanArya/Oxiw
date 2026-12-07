import type { MetadataRoute } from "next";

export default function sitemap(): MetadataRoute.Sitemap {
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL?.replace(/\/+$/, "");
  if (!siteUrl) return [];
  const now = new Date();
  return [
    { url: siteUrl, lastModified: now, changeFrequency: "daily", priority: 1 },
    { url: `${siteUrl}/movies`, lastModified: now, changeFrequency: "daily", priority: 0.9 },
    { url: `${siteUrl}/series`, lastModified: now, changeFrequency: "daily", priority: 0.9 }
  ];
}
