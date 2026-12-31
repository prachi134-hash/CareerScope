
import { useAppState } from "../useAppState";
import { useOutletContext } from "react-router-dom";
import { BarList, DailyChart, Donut, Heatmap, WeekdayChart } from "../components/charts";
import { Chip, DataCard, PageTitle } from "../components/ui";
import { useFetch } from "../hooks";
import { int, windowLabel } from "../lib/format";

export default function Dashboard() {
  const { summary } = useOutletContext();
  const { dashboardRole: role, setDashboardRole: setRole } = useAppState();

  const roles = useFetch("/api/market/roles");
  const q = role ? `?role=${encodeURIComponent(role)}` : "";
  const insight = useFetch(`/api/market/insight${q}`);

  const counters = [
    ["Skills", summary?.skills_tracked],
    ["Locations", summary?.locations],
    ["Postings", summary?.total_jobs],
  ];

  const text = insight.data?.text;

  return (
    <>
      <PageTitle
        title="Market Analytics"
        subtitle={`What employers ask for${summary ? `, based on ${int(summary.total_jobs)} job postings` : ""}. Use it to decide which skills and roles to aim at.`}
      >
        <div className="flex">
          {counters.map(([label, value], i) => (
            <div
              key={label}
              className={`px-6 text-right ${i ? "border-l border-hair" : ""}`}
            >
              <div className="font-mono text-[11px] uppercase tracking-wider text-muted">
                {label}
              </div>
              <div className="font-display text-[34px] leading-[1.1]">
                {value == null ? "-" : int(value)}
              </div>
            </div>
          ))}
        </div>
      </PageTitle>

      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <label className="flex items-center gap-3">
          <span className="font-mono text-[11px] uppercase tracking-wider text-muted">
            Role
          </span>

          <select
            value={role}
            onChange={(e) => setRole(e.target.value)}
            className="border border-hair bg-white px-3.5 py-2 text-[13px] font-medium"
          >
            <option value="">All roles</option>
            {roles.data?.roles.map((r) => (
              <option key={r.role} value={r.role}>
                {r.role}
              </option>
            ))}
          </select>
        </label>

        {summary?.posted_from && (
          <Chip className="uppercase">
            Snapshot: {windowLabel(summary.posted_from, summary.posted_to)}
          </Chip>
        )}
      </div>

      {text && (
        <div className="mb-6 flex items-center gap-3 border border-hair bg-white px-5 py-3.5">
          <span className="text-[14px] leading-relaxed">{text}</span>
        </div>
      )}

      <div className="mb-6 grid gap-6 lg:grid-cols-[1.25fr_1fr]">
        <DataCard
          title="Top Skills in Demand"
          subtitle="Postings that mention each skill"
          path={`/api/market/skills${q}`}
        >
          {(d) => (
            <BarList
              rows={d.skills.map((s, i) => ({
                label: s.skill,
                value: s.job_count,
                display: `${int(s.job_count)} (${Math.round(s.percent)}%)`,
                hot: i === 0,
              }))}
            />
          )}
        </DataCard>

        <DataCard
          title="Location Breakdown"
          subtitle="Where the postings are"
          path={`/api/market/cities${q}`}
        >
          {(d) => (
            <div className="text-[13px]">
              <div className="grid grid-cols-[1fr_80px_60px] pb-2 font-mono text-[11px] uppercase tracking-wider text-muted">
                <span>Location</span>
                <span className="text-right">Postings</span>
                <span className="text-right">Share</span>
              </div>

              {d.cities.map((c, i) => (
                <div
                  key={c.city}
                  className="grid grid-cols-[1fr_80px_60px] items-center gap-3 border-t border-hair py-2.5"
                >
                  <span className="truncate">{c.city}</span>
                  <span className="text-right font-mono">
                    {int(c.job_count)}
                  </span>
                  <span
                    className={`text-right font-mono ${
                      i === 0 ? "text-accent" : "text-muted"
                    }`}
                  >
                    {c.percent}%
                  </span>
                </div>
              ))}
            </div>
          )}
        </DataCard>
      </div>

      <div className="mb-6 grid gap-6 lg:grid-cols-[1.25fr_1fr]">
        <DataCard
          title="Postings per Day"
          subtitle="Daily volume across the snapshot"
          path={`/api/market/daily${q}`}
        >
          {(d) =>
            d.days.length < 2 ? (
              <p className="text-sm text-muted">
                Not enough days of data.
              </p>
            ) : (
              <DailyChart days={d.days} />
            )
          }
        </DataCard>

        <DataCard
          title="Role Mix"
          subtitle="Share of postings by role"
          path="/api/market/roles"
        >
          {(d) => (
            <Donut
              items={d.roles.map((r) => ({
                label: r.role,
                value: r.job_count,
              }))}
            />
          )}
        </DataCard>
      </div>

      <div className="mb-6 grid gap-6 lg:grid-cols-[1.25fr_1fr]">
        <DataCard
          title="What Each Role Asks For"
          subtitle="% of that role's postings that mention the skill"
          path="/api/market/role-skill-matrix"
        >
          {(d) => <Heatmap roles={d.roles} skills={d.skills} />}
        </DataCard>

        <DataCard
          title="Skills Asked Together"
          subtitle="% of postings that mention both"
          path={`/api/market/skill-pairs${q}`}
        >
          {(d) =>
            d.pairs.length === 0 ? (
              <p className="text-sm text-muted">No pairs found.</p>
            ) : (
              <BarList
                labelWidth={140}
                rows={d.pairs.map((p, i) => ({
                  label: `${p.skills[0]} + ${p.skills[1]}`,
                  value: p.percent,
                  display: `${p.percent}%`,
                  hot: i === 0,
                }))}
              />
            )
          }
        </DataCard>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1.25fr_1fr]">
        <DataCard
          title="Top Hiring Companies"
          subtitle="Most postings in this snapshot"
          path={`/api/market/companies${q}`}
        >
          {(d) => (
            <BarList
              labelWidth={140}
              rows={d.companies.map((c, i) => ({
                label: c.company,
                value: c.job_count,
                display: int(c.job_count),
                hot: i === 0,
              }))}
            />
          )}
        </DataCard>

        <DataCard
          title="When Postings Appear"
          subtitle="Average postings per weekday"
          path={`/api/market/weekday${q}`}
        >
          {(d) => <WeekdayChart weekdays={d.weekdays} />}
        </DataCard>
      </div>
    </>
  );
}
