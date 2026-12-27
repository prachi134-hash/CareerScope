import { useFetch } from "../hooks";

export function Card({ title, subtitle, right, className = "", children }) {
  return (
    <section className={`border border-hair bg-white px-5 py-6 sm:px-7 ${className}`}>
      {(title || right) && (
        <div className="mb-[18px] flex items-start justify-between gap-3">
          <div>
            <h2 className="font-display text-[25px] leading-[1.15]">{title}</h2>
            {subtitle && <p className="mt-0.5 text-xs text-muted">{subtitle}</p>}
          </div>
          {right}
        </div>
      )}
      {children}
    </section>
  );
}

const tones = {
  base: "border-hair bg-tint text-muted",
  ok: "border-[#c8ddd4] bg-pine-soft text-pine",
  warn: "border-[#f4cfc4] bg-accent-soft text-accent",
};

export function Chip({ tone = "base", className = "", children }) {
  return (
    <span className={`inline-block border px-2 py-0.5 font-mono text-[11px] font-medium ${tones[tone]} ${className}`}>
      {children}
    </span>
  );
}

const variants = {
  dark: "border-ink bg-ink text-white",
  accent: "border-accent bg-accent text-white",
  outline: "border-ink bg-white text-ink",
};

export const buttonClass = (variant = "dark") =>
  `inline-block border px-[18px] py-2.5 text-center font-mono text-xs font-medium disabled:cursor-not-allowed disabled:opacity-50 ${variants[variant]}`;

export function Button({ variant = "dark", className = "", ...props }) {
  return <button className={`${buttonClass(variant)} ${className}`} {...props} />;
}

export function Spinner({ label = "Loading…" }) {
  return <p className="py-8 text-center font-mono text-xs text-muted">{label}</p>;
}

export function ErrorNote({ message }) {
  if (!message) return null;
  return <p className="border border-[#f4cfc4] bg-accent-soft px-4 py-3 text-[13px] text-accent">{message}</p>;
}

export function PageTitle({ title, subtitle, children }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-6 border-b border-hair pb-5">
      <div>
        <h1 className="font-display text-[40px] leading-[1.04] tracking-tight sm:text-[46px]">{title}</h1>
        <p className="mt-2.5 max-w-[660px] text-muted">{subtitle}</p>
      </div>
      {children}
    </div>
  );
}

// A card that loads its own data. `children` is a function that receives the data.
export function DataCard({ title, subtitle, right, path, className = "", children }) {
  const { data, error, loading } = useFetch(path);

  return (
    <Card title={title} subtitle={subtitle} right={right} className={className}>
      {loading ? <Spinner /> : error ? <ErrorNote message={error} /> : children(data)}
    </Card>
  );
}
