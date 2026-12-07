import type { Metadata } from "next";
import { EmptyState } from "@/components/empty-state";

export const metadata: Metadata = { title: "علاقه‌مندی‌ها", robots: { index: false, follow: false } };

export default function FavoritesPage() {
  return (
    <main className="container">
      <div className="page-heading"><h1>علاقه‌مندی‌های من</h1></div>
      <EmptyState
        title="این بخش هنوز فعال نشده است"
        description="علاقه‌مندی‌ها پس از راه‌اندازی احراز هویت امن و اتصال حساب کاربری فعال می‌شوند."
      />
    </main>
  );
}
