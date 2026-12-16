import type {
  CatalogCategory,
  CatalogItem,
  CatalogListResponse,
  CatalogQuery,
  CatalogTaxonomies
} from "@/types/catalog";

const DEFAULT_API_BASE = "https://oxiw-catalog-core.onrender.com";
const DETAIL_FALLBACK_PAGE_SIZE = 100;

export function getCatalogApiBaseUrl(): string {
  return (process.env.CATALOG_API_BASE_URL || DEFAULT_API_BASE).replace(/\\/+$/, "");
}

export class CatalogApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly code?: string,
    public readonly requestId?: string
  ) {
    super(message);
    this.name = "CatalogApiError";
  }
}

async function requestJson<T>(path: string): Promise<T> {
  const response = await fetch(`${getCatalogApiBaseUrl()}/api/v1/catalog${path}`, {
    cache: "no-store",
    headers: { accept: "application/json" },
    signal: AbortSignal.timeout(10_000)
  });

  const payload: unknown = await response.json().catch(() => null);

  if (!response.ok) {
    const errorPayload =
      payload && typeof payload === "object" && "error" in payload
        ? (payload as { error?: { code?: string; message?: string; requestId?: string } }).error
        : undefined;
    throw new CatalogApiError(
      errorPayload?.message || "ارتباط با کاتالوگ با مشکل روبه‌رو شد.",
      response.status,
      errorPayload?.code,
      errorPayload?.requestId
    );
  }

  return payload as T;
}

export async function listCatalogItems(query: CatalogQuery = {}): Promise<CatalogListResponse> {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== null && String(value).trim() !== "") {
      params.set(key, String(value));
    }
  }
  const suffix = params.size ? `?${params.toString()}` : "";
  return requestJson<CatalogListResponse>(`/items${suffix}`);
}

async function findCatalogItemInPublicList(id: string): Promise<CatalogItem | null> {
  const firstPage = await listCatalogItems({
    page: 1,
    pageSize: DETAIL_FALLBACK_PAGE_SIZE
  });
  const firstMatch = firstPage.data.find((item) => item.id === id);
  if (firstMatch) return firstMatch;

  const pageCount = Math.ceil(firstPage.meta.total / DETAIL_FALLBACK_PAGE_SIZE);
  for (let page = 2; page <= pageCount; page += 1) {
    const response = await listCatalogItems({
      page,
      pageSize: DETAIL_FALLBACK_PAGE_SIZE
    });
    const match = response.data.find((item) => item.id === id);
    if (match) return match;
  }
  return null;
}

export async function getCatalogItem(id: string): Promise<CatalogItem | null> {
  try {
    const response = await requestJson<{ data: CatalogItem }>(`/items/${encodeURIComponent(id)}`);
    return response.data;
  } catch (error) {
    if (error instanceof CatalogApiError && error.status === 404) {
      // The public list is the source used by cards. Re-check it before
      // declaring a detail URL missing, so an endpoint-level lookup mismatch
      // does not hide an item that is already publicly listed.
      return findCatalogItemInPublicList(id);
    }
    throw error;
  }
}

export async function listCatalogCategories(): Promise<CatalogCategory[]> {
  const response = await requestJson<{ data: CatalogCategory[] }>("/categories");
  return response.data;
}

export async function getCatalogTaxonomies(): Promise<CatalogTaxonomies> {
  const response = await requestJson<{ data: CatalogTaxonomies }>("/taxonomies");
  return response.data;
}

export async function getCatalogReadiness(): Promise<boolean> {
  try {
    const response = await fetch(`${getCatalogApiBaseUrl()}/health/ready`, {
      cache: "no-store",
      signal: AbortSignal.timeout(5_000)
    });
    if (!response.ok) return false;
    const body = await response.json() as { status?: string };
    return body.status === "ready";
  } catch {
    return false;
  }
}
