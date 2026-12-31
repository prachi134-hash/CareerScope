import { Fragment } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { dayLabel, heatStyle, int, kfmt, shortRole } from "../lib/format";

// rows: [{ label, value, display, hot }]
export function BarList({ rows, max, labelWidth = 112 }) {
  const top = max ?? Math.max(...rows.map((r) => r.value), 1);

  return rows.map((r) => (
    <div
      key={r.label}
      className="my-3 grid items-center gap-3.5 text-[13px]"
      style={{ gridTemplateColumns: `${labelWidth}px 1fr auto` }}
    >
      <span className="truncate">{r.label}</span>
      <div className="h-[11px] bg-tint">
        <div
          className={`h-[11px] ${r.hot ? "bg-accent" : "bg-ink"}`}
          style={{ width: r.value > 0 ? `${(r.value / top) * 100}%` : "2px" }}
        />
      </div>
      <span className="text-right font-mono text-xs">{r.display}</span>
    </div>
  ));
}

const PALETTE = [
  "#141413",
  "#C43E1A",
  "#1F5E4B",
  "#5C5A54",
  "#A6A29A",
  "#D5D2C9",
  "#E9E6DE",
];

// items: [{ label, value }]
export function Donut({ items }) {
  const total = items.reduce((s, i) => s + i.value, 0) || 1;
  const r = 54;
  const C = 2 * Math.PI * r;
  const segs = items.reduce((result, it, i) => {
    const offset = result.length > 0
      ? result[result.length - 1].offset + result[result.length - 1].len
      : 0;
    const len = (it.value / total) * C;

    return [
      ...result,
      {
        ...it,
        color: PALETTE[i % PALETTE.length],
        len,
        offset,
      },
    ];
  }, []);

  return (
    <div className="flex flex-col items-center gap-6 sm:flex-row">
      <svg
        width="150"
        height="150"
        viewBox="0 0 140 140"
        role="img"
        aria-label="Donut chart of postings by role"
        className="shrink-0"
      >
        {segs.map((s) => (
          <circle
            key={s.label}
            cx="70"
            cy="70"
            r={r}
            fill="none"
            stroke={s.color}
            strokeWidth="20"
            strokeDasharray={`${Math.max(s.len - 1.5, 0)} ${C - s.len + 1.5}`}
            strokeDashoffset={-s.offset}
            transform="rotate(-90 70 70)"
          />
        ))}
      </svg>

      <ul className="w-full flex-1 space-y-2 text-xs">
        {segs.map((s) => (
          <li key={s.label} className="flex items-center gap-2.5">
            <i
              className="inline-block h-2.5 w-2.5 shrink-0"
              style={{ background: s.color }}
            />
            <span className="flex-1 truncate">{s.label}</span>
            <span className="font-mono">
              {Math.round((s.value / total) * 100)}%
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

// roles: ["Backend Developer", ...], skills: [{ skill, values: [..] }]
export function Heatmap({ roles, skills }) {
  return (
    <div className="overflow-x-auto">
      <div
        className="grid min-w-[480px] items-center gap-1 text-xs"
        style={{ gridTemplateColumns: `84px repeat(${roles.length}, 1fr)` }}
      >
        <span />

        {roles.map((r) => (
          <span key={r} className="text-center text-[11px] text-muted">
            {shortRole(r)}
          </span>
        ))}

        {skills.map((s) => (
          <Fragment key={s.skill}>
            <span>{s.skill}</span>
            {s.values.map((v, i) => (
              <span
                key={i}
                className="py-2 text-center font-mono font-medium"
                style={heatStyle(v)}
              >
                {v}
              </span>
            ))}
          </Fragment>
        ))}
      </div>
    </div>
  );
}

const axis = {
  fontSize: 11,
  fill: "#5C5A54",
  fontFamily: "JetBrains Mono, monospace",
};

const tip = {
  border: "1px solid #E2DFD7",
  borderRadius: 0,
  boxShadow: "none",
  fontSize: 12,
};

export function DailyChart({ days }) {
  const data = days.map((d) => ({
    label: dayLabel(d.day),
    count: d.job_count,
  }));

  return (
    <div className="h-[220px]">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid stroke="#E2DFD7" vertical={false} />
          <XAxis
            dataKey="label"
            tick={axis}
            tickLine={false}
            axisLine={{ stroke: "#E2DFD7" }}
            interval="preserveStartEnd"
            minTickGap={36}
          />
          <YAxis
            tick={axis}
            tickLine={false}
            axisLine={false}
            width={44}
            tickFormatter={kfmt}
          />
          <Tooltip
            formatter={(v) => [int(v), "Postings"]}
            contentStyle={tip}
          />
          <Area
            type="monotone"
            dataKey="count"
            stroke="#141413"
            strokeWidth={2}
            fill="#F2EFE9"
            dot={false}
            activeDot={{ r: 4, fill: "#C43E1A", stroke: "#C43E1A" }}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function WeekdayChart({ weekdays }) {
  const max = Math.max(...weekdays.map((d) => d.avg_postings));

  return (
    <div className="h-[220px]">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={weekdays} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid stroke="#E2DFD7" vertical={false} />
          <XAxis
            dataKey="day"
            tick={axis}
            tickLine={false}
            axisLine={{ stroke: "#E2DFD7" }}
          />
          <YAxis
            tick={axis}
            tickLine={false}
            axisLine={false}
            width={44}
            tickFormatter={kfmt}
          />
          <Tooltip
            cursor={{ fill: "#F2EFE9" }}
            formatter={(v) => [int(v), "Average postings"]}
            contentStyle={tip}
          />
          <Bar dataKey="avg_postings" maxBarSize={34}>
            {weekdays.map((d) => (
              <Cell
                key={d.day}
                fill={d.avg_postings === max ? "#C43E1A" : "#141413"}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
