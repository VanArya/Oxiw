import type { Metadata } from "next";
export const metadata: Metadata = { title: "شرایط استفاده", robots: { index: false, follow: true } };
export default function TermsPage() {
  return (
    <main className="container">
      <div className="page-heading"><h1>شرایط استفاده</h1></div>
      <div className="notice">متن نهایی شرایط استفاده تا بررسی حقوقی و تأیید مالک منتشر نمی‌شود.</div>
    </main>
  );
}
