export function safeHttpsUrl(value?: string): string | undefined {
  if (!value || value.length > 2048) return undefined;
  try {
    const url = new URL(value);
    if (url.protocol !== "https:" || !url.hostname) return undefined;
    return url.toString();
  } catch {
    return undefined;
  }
}
