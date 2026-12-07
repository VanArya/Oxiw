type SearchFormProps = {
  compact?: boolean;
  initialQuery?: string;
};

export function SearchForm({ compact = false, initialQuery = "" }: SearchFormProps) {
  return (
    <form className="search-form" action="/search" method="get" role="search">
      <input
        type="search"
        name="q"
        defaultValue={initialQuery}
        placeholder="نام فیلم یا سریال را جست‌وجو کن..."
        aria-label="عبارت جست‌وجو"
        maxLength={100}
      />
      <button className="button button-primary" type="submit">
        {compact ? "جست‌وجو" : "شروع جست‌وجو"}
      </button>
    </form>
  );
}
