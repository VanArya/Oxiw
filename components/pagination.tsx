import Link from "next/link";

export function Pagination({ page, pageSize, total, basePath, query = {} }: {
  page: number; pageSize: number; total: number; basePath: string;
  query?: Record<string, string | undefined>;
}) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (pages <= 1) return null;
  const href = (target: number) => {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(query)) if (value) params.set(key, value);
    params.set("page", String(target));
    return `${basePath}?${params.toString()}`;
  };
  return (
    <nav aria-label="صفحه‌بندی" className="footer-links" style={{ justifyContent: "center", marginTop: 28 }}>
      {page > 1 ? <Link className="button" href={href(page - 1)}>قبلی</Link> : null}
      <span style={{ color: "var(--muted)", alignSelf: "center" }}>
        صفحه {new Intl.NumberFormat("fa-IR").format(page)} از {new Intl.NumberFormat("fa-IR").format(pages)}
      </span>
      {page < pages ? <Link className="button" href={href(page + 1)}>بعدی</Link> : null}
    </nav>
  );
}
