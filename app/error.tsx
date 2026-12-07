"use client";

import { useEffect } from "react";

export default function ErrorPage({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => {
    // The digest is safe to retain for support correlation; never log raw server error messages.
    if (error.digest) console.error("OXIW_PAGE_ERROR", { digest: error.digest });
  }, [error]);

  return (
    <main className="container" style={{ paddingBlock: 70 }}>
      <div className="error-state">
        <strong>در نمایش این صفحه خطایی رخ داد</strong>
        <p>می‌توانی دوباره تلاش کنی یا به صفحه اصلی برگردی.</p>
        <button className="button button-primary" onClick={() => reset()}>تلاش دوباره</button>
      </div>
    </main>
  );
}
