import { useEffect, useRef } from "react";
import { useSearchParams } from "react-router-dom";
import { api } from "../api";
import { BarList } from "../components/charts";
import { Button, Card, Chip, ErrorNote } from "../components/ui";
import { useFetch } from "../hooks";
import { clean, fitLabel, fitTone, joinList } from "../lib/format";
import { useAppState } from "../useAppState";

// Shows [X] placeholders in the accent colour
function Highlight({ text }) {
  return (
    <>
      {text.split(/(\[[^\]]+\])/).map((part, i) =>
        /^\[[^\]]+\]$/.test(part) ? <b key={i} className="text-accent">{part}</b> : <span key={i}>{part}</span>
      )}
    </>
  );
}

const small = "font-mono text-[11px] uppercase tracking-wider text-muted";

function AiSections({ coach }) {
  return (
    <>
      <div className="mb-6 flex flex-wrap items-center gap-3 border border-hair bg-white px-5 py-3.5">
        <b className="text-accent">âœ¦</b>
        <span>
          The sections below are written by AI. They are drafts, checked for format and for invented numbers.
          Only add skills and results you actually have.
        </span>
      </div>

      <div className={`mb-6 grid items-start gap-6 ${coach.bullet_rewrites.length ? "lg:grid-cols-[1fr_1.25fr]" : ""}`}>
        <Card title="What's Working" subtitle="Strengths tied to skills found in your resume" right={<Chip>AI-WRITTEN</Chip>}>
          <ol className="space-y-3.5">
            {coach.strengths.map((s, i) => (
              <li key={s.title} className="flex gap-3">
                <b className="pt-0.5 font-mono text-xs text-accent">0{i + 1}</b>
                <div>
                  <b className="text-sm">{s.title}</b>
                  <p className="mt-0.5 text-[13px] text-muted">{s.detail}</p>
                </div>
              </li>
            ))}
          </ol>
        </Card>

        {coach.bullet_rewrites.length > 0 && (
          <Card title="Stronger Bullet Points" subtitle="Your own bullets, rewritten for this target" right={<Chip>AI-WRITTEN</Chip>}>
            {coach.bullet_rewrites.map((b, i) => (
              <div key={i} className={`grid gap-3 py-3 sm:grid-cols-2 sm:gap-7 ${i ? "border-t border-hair" : ""}`}>
                <div>
                  <div className={small}>Before</div>
                  <p className="mt-1.5 text-muted line-through">{b.original}</p>
                </div>
                <div>
                  <div className={`${small} !text-pine`}>After</div>
                  <p className="mt-1.5"><Highlight text={b.improved} /></p>
                </div>
              </div>
            ))}
          </Card>
        )}
      </div>

      {coach.project_ideas.length > 0 && (
        <Card title="Project Improvements" subtitle="What to add to each project in your resume to fit this target" right={<Chip>AI-WRITTEN</Chip>}>
          <div className="grid gap-4 md:grid-cols-3">
            {coach.project_ideas.map((p) => (
              <div key={p.project} className="border border-hair p-4">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <b>{p.project}</b>
                  {p.helps_with.length > 0 && <Chip tone="warn">Helps with {p.helps_with.join(", ")}</Chip>}
                </div>
                <ul className="mt-2.5 list-disc space-y-1.5 pl-[18px] text-[#3b3a36]">
                  {p.actions.map((a) => <li key={a}>{a}</li>)}
                </ul>
              </div>
            ))}
          </div>
        </Card>
      )}
    </>
  );
}

function Results({ r }) {
  const isRole = r.mode === "role";
  const { matched_skills: matched, missing_skills: missing } = r;
  const total = matched.length + missing.length;
  const score = Math.round(r.final_score);
  const label = fitLabel(score);
  const gaps = missing.slice(0, 5);
  const gapMax = Math.max(...gaps.map((g) => g.percent), 1);
  const extra = r.skills_found.filter((s) => !matched.some((m) => m.skill === s));
  const title = isRole ? r.role : "the pasted job description";
  const coach = r.coach;

  const sentence =
    `You have ${matched.length} of the ${total} skills ${isRole ? "this role" : "this job"} asks for.` +
    (gaps.length ? ` The biggest gaps are ${joinList(gaps.slice(0, 3).map((g) => g.skill))}.` : "");

  return (
    <>
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-display text-[25px]">Results for {title}</h2>
        <Chip>SCORES AND CHECKS COMPUTED Â· ADVICE WRITTEN BY AI</Chip>
      </div>

      <div className={`mb-6 grid gap-6 ${isRole ? "lg:grid-cols-[1fr_1.25fr]" : ""}`}>
        <Card title="Match Score" subtitle="How well your resume fits" right={<Chip>COMPUTED</Chip>}>
          <div className="flex items-end gap-5">
            <div className="font-display text-[96px] leading-[.95] tracking-tight">{score}</div>
            <div className="pb-2">
              <div className="font-mono text-muted">/ 100</div>
              <Chip tone={fitTone(label)} className="mt-1.5 uppercase">{label} fit</Chip>
            </div>
          </div>
          <p className="mb-2.5 mt-3.5 text-[#3b3a36]">{sentence}</p>
          <p className="font-mono text-xs text-muted">
            Skill overlap {Math.round(r.breakdown.skill_overlap)} Â· Text similarity {Math.round(r.breakdown.text_similarity)}
          </p>
        </Card>

        {isRole && (
          <Card title="Roles You Fit" subtitle="Your resume scored against every role" right={<Chip>COMPUTED</Chip>}>
            <BarList
              labelWidth={150} max={100}
              rows={r.role_fits.map((f, i) => ({
                label: f.role, value: f.score, hot: i === 0,
                display: (
                  <>
                    <span className="mr-2">{Math.round(f.score)}</span>
                    <Chip tone={fitTone(f.label)} className="uppercase">{f.label}</Chip>
                  </>
                ),
              }))}
            />
          </Card>
        )}
      </div>

      <div className="mb-6 grid gap-6 lg:grid-cols-[1.25fr_1fr]">
        <Card title="Coverage by Skill Area" subtitle="Required skills you already have" right={<Chip>COMPUTED</Chip>}>
          <BarList
            labelWidth={140} max={100}
            rows={r.coverage.map((c) => ({
              label: c.area, value: c.percent, display: `${c.have} of ${c.total}`, hot: c.have === 0,
            }))}
          />
        </Card>

        <Card title="Skills to Learn First" subtitle="Ranked by how often postings ask for them" right={<Chip>COMPUTED</Chip>}>
          {gaps.length === 0 ? (
            <p className="text-sm text-muted">You have every skill this target asks for.</p>
          ) : (
            <>
              {gaps.map((g, i) => (
                <div key={g.skill} className={`grid grid-cols-[30px_1fr_90px_44px] items-center gap-3 py-3 ${i ? "border-t border-hair" : ""}`}>
                  <span className="font-mono text-xs text-accent">0{i + 1}</span>
                  <b className="truncate">{g.skill}</b>
                  <div className="h-[11px] bg-tint"><div className="h-[11px] bg-accent" style={{ width: `${(g.percent / gapMax) * 100}%` }} /></div>
                  <span className="text-right font-mono text-xs">{Math.round(g.percent)}%</span>
                </div>
              ))}
              <p className="mt-3 text-xs text-muted">
                Share of {isRole ? `${r.role} postings` : "all postings"} that mention the skill.
              </p>
            </>
          )}
        </Card>
      </div>

      <div className="mb-6 grid gap-6 lg:grid-cols-[1.25fr_1fr]">
        <Card title="Resume Checks" subtitle="Quick checks on how your resume reads" right={<Chip>COMPUTED</Chip>}>
          {r.checks.map((c, i) => (
            <div key={c.key} className={`grid items-center gap-2 py-2.5 text-[13px] sm:grid-cols-[150px_1fr_64px] sm:gap-3 ${i ? "border-t border-hair" : ""}`}>
              <b>{c.title}</b>
              <span className="text-[#3b3a36]">{clean(c.detail)}</span>
              <Chip tone={c.status === "pass" ? "ok" : "warn"} className="text-center uppercase">{c.status}</Chip>
            </div>
          ))}
          <p className="mt-3 text-xs text-muted">Approximate. Based on the text read from your PDF.</p>
        </Card>

        <Card title="Skills Found in Your Resume" subtitle="What the analysis detected" right={<Chip>COMPUTED</Chip>}>
          <div className={small}>Match what {isRole ? "this role" : "this job"} asks for</div>
          <div className="mb-5 mt-2 flex flex-wrap gap-1.5">
            {matched.length ? matched.map((m) => <Chip key={m.skill} tone="ok">{m.skill}</Chip>) : <span className="text-sm text-muted">None yet.</span>}
          </div>
          {extra.length > 0 && (
            <>
              <div className={small}>Other skills found</div>
              <div className="mt-2 flex flex-wrap gap-1.5">{extra.map((s) => <Chip key={s}>{s}</Chip>)}</div>
            </>
          )}
          <p className="mt-4 text-xs text-muted">Skills are found from a list of 94. Skills outside the list are not detected.</p>
        </Card>
      </div>

      {coach?.source === "ai" && <AiSections coach={coach} />}
      {coach && coach.source !== "ai" && (
        <div className="border border-hair bg-white px-5 py-4 text-[13px] text-muted">
          {coach.reason === "limited"
            ? "The daily limit for AI advice has been reached, so the written suggestions are unavailable. The score, gaps and checks above are still valid. Try again tomorrow."
            : "AI advice is unavailable right now. The score, gaps and checks above are computed and still valid."}
        </div>
      )}
    </>
  );
}

export default function ResumeAnalysis() {
  const roles = useFetch("/api/market/roles");
  const [params] = useSearchParams();
  const { resume } = useAppState();
  const {
    mode, setMode,
    role, setRole,
    jd, setJd,
    file, setFile,
    loading, setLoading,
    error, setError,
    result, setResult,
  } = resume;
  const fileInput = useRef(null);
  const resultsTop = useRef(null);
  const autoRan = useRef(false);

  useEffect(() => {
    if (!role && roles.data?.roles.length) setRole(roles.data.roles[0].role);
  }, [roles.data, role, setRole]);

  async function run({ sample = false } = {}) {
    setError("");
    if (!sample && !file) return setError("Choose a PDF resume first, or try the sample resume.");
    if (mode === "jd" && jd.trim().length < 100) return setError("Paste the full job description (at least 100 characters).");

    const form = new FormData();
    if (sample) form.append("sample", "1");
    else form.append("resume", file);
    if (mode === "jd") form.append("job_description", jd);
    else form.append("role", role);

    setLoading(true);
    try {
      setResult(await api("/api/resume/analyze", { method: "POST", form }));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  // /resume?sample=1 (the link on the How it works page) runs the sample straight away
  useEffect(() => {
    if (params.get("sample") === "1" && role && !autoRan.current) {
      autoRan.current = true;
      run({ sample: true });
    }
  }, [role]); // eslint-disable-line react-hooks/exhaustive-deps

  const seenResult = useRef(result);

  useEffect(() => {
    if (result && result !== seenResult.current) {
      seenResult.current = result;
      resultsTop.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [result]);

  const step = "font-mono text-[11px] uppercase tracking-wider text-muted";

  return (
    <>
      <div className="mb-5 border-b border-hair pb-5">
        <h1 className="font-display text-[40px] leading-[1.04] tracking-tight sm:text-[46px]">Resume Analysis</h1>
        <p className="mt-2.5 max-w-[660px] text-muted">
          See how your resume matches a role or one specific job, what to learn first, and exactly what to change.
          Three steps, about a minute.
        </p>
      </div>

      <div className="mb-7 grid gap-6 border border-hair bg-white px-5 py-6 sm:px-7 lg:grid-cols-[1.2fr_1fr_auto] lg:items-start">
        <div>
          <div className={step}>1 Â· Resume (PDF)</div>
          <button
            type="button" onClick={() => fileInput.current.click()}
            className="mt-2 flex w-full items-center justify-between gap-3 border border-dashed border-[#a6a29a] px-3.5 py-3 text-left"
          >
            <span className="truncate font-mono text-xs">{file ? file.name : "Choose a PDF file"}</span>
            <span className="shrink-0 text-xs text-muted">{file ? "Replace" : "Browse"}</span>
          </button>
          <input ref={fileInput} type="file" accept="application/pdf" className="hidden" onChange={(e) => setFile(e.target.files[0] || null)} />
          <p className="mt-2 text-xs text-muted">
  Your PDF is processed in memory, not permanently stored by CareerScope.
  For AI coaching, up to 6,000 characters of resume text are sent to Google
  Gemini after email addresses and phone numbers are redacted. Other personal
  details may remain. Avoid uploading sensitive information.
</p>
        </div>

        <div>
          <div className={step}>2 Â· Compare with</div>
          <div className="mt-2 flex gap-2">
            <div className="flex border border-hair font-mono text-xs">
              {[["role", "Target role"], ["jd", "Job description"]].map(([key, text]) => (
                <button
                  key={key} type="button" onClick={() => setMode(key)} aria-pressed={mode === key}
                  className={`px-3 py-2.5 ${mode === key ? "bg-ink text-white" : "text-muted"}`}
                >
                  {text}
                </button>
              ))}
            </div>
            {mode === "role" && (
              <select value={role} onChange={(e) => setRole(e.target.value)} aria-label="Target role"
                      className="min-w-0 flex-1 border border-hair bg-white px-3 py-2 text-[13px] font-medium">
                {roles.data?.roles.map((r) => <option key={r.role} value={r.role}>{r.role}</option>)}
              </select>
            )}
          </div>
          {mode === "jd" && (
            <textarea
              value={jd} onChange={(e) => setJd(e.target.value)} rows={5} aria-label="Job description"
              placeholder="Paste the full job description here"
              className="mt-2 w-full border border-hair bg-white p-3 text-[13px]"
            />
          )}
        </div>

        <div>
          <div className={step}>3 Â· Run</div>
          <div className="mt-2 flex flex-wrap gap-2.5 lg:flex-col">
            <Button variant="accent" disabled={loading} onClick={() => run()}>{loading ? "Analyzingâ€¦" : "Analyze"}</Button>
            <Button variant="outline" disabled={loading} onClick={() => run({ sample: true })}>Try sample resume</Button>
          </div>
        </div>
      </div>

      <ErrorNote message={error} />
      {loading && <p className="py-6 text-center font-mono text-xs text-muted">Reading your resume and writing advice. This can take up to 20 seconds.</p>}

      <div ref={resultsTop} className="scroll-mt-6">
        {result && !loading && <Results r={result} />}
      </div>
    </>
  );
}
