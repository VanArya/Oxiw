import type { Metadata } from "next";
import { EmptyState } from "@/components/empty-state";

export const metadata: Metadata = { title: "حساب کاربری", robots: { index: false, follow: false } };

export default function AccountPage() {
  return (
    <main className="container">
      <div className="page-heading"><h1>حساب کاربری</h1></div>
      <EmptyState
        title="ورود امن در حال آماده‌سازی است"
        description="تا زمان تعیین روش مهاجرت حساب‌های قدیمی و تأیید تنظیمات Firebase، ورود و عملیات کیف پول در سایت جدید غیرفعال می‌ماند."
      />
    </main>
  );
}
