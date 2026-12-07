"use client";

import Link from "next/link";
import { useState } from "react";
import type { CatalogCountry, CatalogGenre } from "@/types/catalog";

type Props = {
  countries?: CatalogCountry[];
  genres?: CatalogGenre[];
  initialQuery?: string;
  initialOrigin?: string;
  initialCountry?: string;
  initialGenre?: string;
  showYear?: boolean;
  initialYear?: string;
  initialSort?: string;
  clearHref?: string;
};

export function FilterForm({
  countries = [], genres = [], initialQuery = "", initialOrigin = "",
  initialCountry = "", initialGenre = "", showYear = false, initialYear = "", initialSort = "", clearHref
}: Props) {
  const [origin, setOrigin] = useState(initialCountry ? "" : initialOrigin);
  const [countryId, setCountryId] = useState(initialCountry);

  return (
    <form className="filter-panel" action="" method="get">
      <div className="filter-field" style={{ flex: "1 1 220px" }}>
        <label htmlFor="q">جست‌وجو</label>
        <input id="q" name="q" type="search" defaultValue={initialQuery} maxLength={100} placeholder="عنوان، بازیگر یا کد سیستم" />
      </div>
      <div className="filter-field">
        <label htmlFor="origin">مبدأ تولید</label>
        <select id="origin" name="origin" value={origin} onChange={(event) => {
          const value = event.target.value;
          setOrigin(value);
          if (value) setCountryId("");
        }}>
          <option value="">همه</option>
          <option value="iranian">ایرانی</option>
          <option value="foreign">خارجی</option>
        </select>
      </div>
      <div className="filter-field">
        <label htmlFor="countryId">کشور</label>
        <select id="countryId" name="countryId" value={countryId} onChange={(event) => {
          const value = event.target.value;
          setCountryId(value);
          if (value) setOrigin("");
        }}>
          <option value="">همه کشورها</option>
          {countries.map((country) => <option key={country.id} value={country.id}>{country.labelFa}</option>)}
        </select>
      </div>
      {genres.length ? (
        <div className="filter-field">
          <label htmlFor="genreId">ژانر</label>
          <select id="genreId" name="genreId" defaultValue={initialGenre}>
            <option value="">همه ژانرها</option>
            {genres.map((genre) => <option key={genre.id} value={genre.id}>{genre.labelFa}</option>)}
          </select>
        </div>
      ) : null}
      <div className="filter-field">
        <label htmlFor="sort">مرتب‌سازی</label>
        <select id="sort" name="sort" defaultValue={initialSort}>
          <option value="">ترتیب پیش‌فرض</option>
          <option value="rating_desc">بالاترین امتیاز</option>
        </select>
      </div>
      {showYear ? (
        <div className="filter-field">
          <label htmlFor="year">سال تولید</label>
          <input id="year" name="year" inputMode="numeric" pattern="[0-9۰-۹]{4}" maxLength={4} defaultValue={initialYear} placeholder="مثلاً ۲۰۲۴" />
        </div>
      ) : null}
      {clearHref ? <Link className="button" href={clearHref}>پاک‌کردن فیلترها</Link> : null}
      <button className="button button-primary" type="submit">اعمال فیلتر</button>
    </form>
  );
}
