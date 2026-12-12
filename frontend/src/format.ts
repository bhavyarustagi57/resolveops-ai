const indianCurrency = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  currencyDisplay: "narrowSymbol",
  maximumFractionDigits: 2,
});

export function formatCurrency(amount: string | number, currency = "INR") {
  const numeric = Number(amount);
  if (!Number.isFinite(numeric)) return "Unavailable";
  if (currency !== "INR") {
    return `${currency} ${numeric.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
  }
  const hasPaise = Math.round(numeric * 100) % 100 !== 0;
  return new Intl.NumberFormat("en-IN", {
    ...indianCurrency.resolvedOptions(),
    currencyDisplay: "narrowSymbol",
    minimumFractionDigits: hasPaise ? 2 : 0,
    maximumFractionDigits: 2,
  }).format(numeric);
}

export function formatFindingExposure(amount: string | null, currency = "INR") {
  return amount === null
    ? "Exposure unknown"
    : `${formatCurrency(amount, currency)} reconciliation exposure`;
}

export function formatStatus(value: string) {
  const normalized = value.replaceAll("_", " ").toLowerCase();
  return normalized.charAt(0).toUpperCase() + normalized.slice(1);
}

export function formatDateTime(value: string | null | undefined) {
  if (!value) return "Not available";
  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

export function formatDuration(milliseconds: number | undefined) {
  if (milliseconds === undefined) return "Unavailable";
  if (milliseconds < 1000) return `${milliseconds} ms`;
  return `${(milliseconds / 1000).toFixed(1)} s`;
}

export function shortReference(value: string) {
  return value.length > 12 ? value.slice(0, 8).toUpperCase() : value;
}
