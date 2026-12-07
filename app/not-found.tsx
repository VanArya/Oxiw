import Link from "next/link";
export default function NotFound() {
  return (
    <main className="container" style={{ paddingBlock: 70 }}>
      <div className="empty-state">
        <strong>صفحه یا محتوای موردنظر پیدا نشد</strong>
        <p>ممکن است محتوا حذف یا از دسترس خارج شده باشد.</p>
        <Link className="button button-primary" href="/">بازگشت به خانه</Link>
      </div>
    </main>
  );
}
