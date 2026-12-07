export type CatalogKind = "movie" | "series";

export interface CatalogCountry {
  id: string;
  labelFa: string;
}

export interface CatalogGenre {
  id: string;
  labelFa: string;
}

export interface CatalogSeriesMetadata {
  startYear?: number;
  endYear?: number;
  isOngoing?: boolean;
  seasonsAndEpisodes?: string | number;
}

export interface CatalogItem {
  id: string;
  kind: CatalogKind;
  title: string;
  systemCode?: string;
  actors?: string;
  summary?: string;
  language?: string;
  trailerUrl?: string;
  posterUrl?: string;
  urlId?: string;
  rating?: number;
  suggested?: boolean;
  releaseYear?: number;
  countries?: CatalogCountry[];
  genres?: CatalogGenre[];
  seriesMetadata?: CatalogSeriesMetadata;
}

export interface CatalogMeta {
  page: number;
  pageSize: number;
  total: number;
  filtersApplied: Record<string, string | number>;
}

export interface CatalogListResponse {
  data: CatalogItem[];
  meta: CatalogMeta;
}

export interface CatalogCategory {
  id: string;
  slug: string;
  localizedTitle: Record<string, string>;
  sortOrder: number;
  filters?: unknown;
}

export interface CatalogTaxonomies {
  country: CatalogCountry[];
  genre?: CatalogGenre[];
}

export interface CatalogQuery {
  kind?: CatalogKind;
  countryId?: string;
  origin?: "iranian" | "foreign";
  genreId?: string;
  category?: string;
  q?: string;
  year?: number;
  sort?: "rating_desc";
  page?: number;
  pageSize?: number;
}
