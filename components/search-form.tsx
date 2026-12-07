type SearchFormProps = {
  compact?: boolean;
  initialQuery?: string;
  initialCategory?: string;
  initialKind?: string;
};

export function SearchForm({ compact = false, initialQuery = "", initialCategory, initialKind }: SearchFormProps) {
  return (
    <form className="search-form" action="/search" method="get" role="search">
      {initialCategory ? <input type="hidden" name="category" value={initialCategory} /> : null}
      {initialKind === "movie" || initialKind === "series" ? <input type="hidden" name="kind" value={initialKind} /> : null}
      <input
        type="search"
        name="q"
        defaultValue={initialQuery}
        placeholder="عنوان، بازیگر یا کد سیستم را جست‌وجو کن..."
        aria-label="عبارت جست‌وجو"
        maxLength={100}
      />
      <button className="button button-primary" type="submit">
        {compact ? "جست‌وجو" : "شروع جست‌وجو"}
      </button>
    </form>
  );
}
