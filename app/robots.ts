import type { MetadataRoute } from "next";
import { getSiteOrigin } from "@/lib/site-url";

export default function robots(): MetadataRoute.Robots {
  const siteOrigin = getSiteOrigin();
  return {
    rules: {
      userAgent: "*",
      allow: "/",
      disallow: ["/account", "/favorites", "/health"]
    },
    ...(siteOrigin ? { sitemap: `${siteOrigin}/sitemap.xml` } : {})
  };
}
