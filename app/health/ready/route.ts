import { getCatalogReadiness } from "@/lib/catalog-api";

export const dynamic = "force-dynamic";

export async function GET() {
  const ready = await getCatalogReadiness();
  return Response.json(
    { status: ready ? "ready" : "not_ready", dependencies: { catalog: ready ? "ready" : "unavailable" } },
    { status: ready ? 200 : 503, headers: { "cache-control": "no-store" } }
  );
}
