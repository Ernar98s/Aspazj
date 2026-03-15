export function parsePrice(value) {
  if (value === null || value === undefined) {
    return 0;
  }

  const normalized = String(value)
    .replace(/[^\d,.-]/g, "")
    .replace(",", ".");

  const parsed = Number.parseFloat(normalized);
  return Number.isFinite(parsed) ? parsed : 0;
}
