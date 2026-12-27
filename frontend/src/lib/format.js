export const int = (n) => Number(n).toLocaleString("en-US");

export const kfmt = (v) =>
  v >= 1000 ? `${+(v / 1000).toFixed(1)}k` : v;

// The backend sometimes sends &quot; in short messages
export const clean = (s) => String(s ?? "").replaceAll("&quot;", '"');

const fmt = (iso, opts) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString("en-GB", opts);

export function windowLabel(from, to) {
  if (!from || !to) return "";

  const sameYear = from.slice(0, 4) === to.slice(0, 4);

  const start = fmt(
    from,
    sameYear
      ? { day: "numeric", month: "short" }
      : { day: "numeric", month: "short", year: "numeric" }
  );

  return `${start} to ${fmt(to, {
    day: "numeric",
    month: "short",
    year: "numeric",
  })}`;
}

export const dayLabel = (iso) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
  });

export const shortRole = (r) =>
  r.replace(" Developer", "").replace(" Engineer", " Eng.");

export const fitLabel = (s) =>
  s >= 70 ? "Strong" : s >= 55 ? "Good" : s >= 40 ? "Partial" : "Low";

export const fitTone = (label) =>
  label === "Strong" || label === "Good"
    ? "ok"
    : label === "Partial"
      ? "warn"
      : "base";

export const joinList = (items) =>
  items.length <= 1
    ? items.join("")
    : `${items.slice(0, -1).join(", ")} and ${items[items.length - 1]}`;

export function heatStyle(v) {
  if (v >= 75) return { background: "#1F5E4B", color: "#fff" };
  if (v >= 55) return { background: "#3F7D68", color: "#fff" };
  if (v >= 35) return { background: "#A3CBBB" };
  if (v >= 15) return { background: "#D9E8E1" };

  return { background: "#F2EFE9", color: "#5C5A54" };
}
