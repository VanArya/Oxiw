import type { Metadata } from "next";
export const metadata: Metadata = { title: "حریم خصوصی", robots: { index: false, follow: true } };
export default function PrivacyPage() {
  return (
    <main className="container">
      <div className="page-heading"><h1>حریم خصوصی</h1></div>
      <div className="notice">سیاست نهایی حریم خصوصی پس از تعیین روش احراز هویت و چرخه نگهداری داده‌ها منتشر می‌شود.</div>
    </main>
  );
}
