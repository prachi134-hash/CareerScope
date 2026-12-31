import { Link } from "react-router-dom";
import { GITHUB } from "../lib/config";
import { Card, PageTitle } from "../components/ui";
import { buttonClass } from "../lib/styles";

const steps = [
  ["1", "Explore the market", "See which skills, locations and roles employers ask for. Use the role filter to focus on one role.", "/", "Open the Dashboard →"],
  ["2", "Check your resume", "Upload a PDF, then pick a target role or paste one job description. No resume handy? Try the sample.", "/resume", "Open Resume Analysis →"],
  ["3", "Act on the results", "Learn the missing skills, fix what the checks flag, and use the rewritten bullets and project ideas as drafts.", "/resume?sample=1", "Try the sample resume →"],
];

export default function HowItWorks() {
  return (
    <>
      <PageTitle title="How it works" subtitle="A two-minute guide to what this site shows and how to use it." />
      <div className="mb-6 grid gap-6 md:grid-cols-3">
        {steps.map(([n, title, text, to, label]) => (
          <Card key={n}>
            <div className="font-mono text-xs text-accent">STEP {n}</div>
            <h2 className="mb-2 mt-1.5 font-display text-[25px] leading-[1.15]">{title}</h2>
            <p className="mb-4 text-[13px] text-[#3b3a36]">{text}</p>
            <Link to={to} className="inline-block border border-hair bg-white px-3 py-1.5 font-mono text-xs">{label}</Link>
          </Card>
        ))}
      </div>
      <div className="flex flex-wrap items-center gap-4">
        <a href={GITHUB} target="_blank" rel="noopener noreferrer" className={buttonClass("dark")}>View the code on GitHub ↗</a>
        <span className="text-xs text-muted">The README has the technical details.</span>
      </div>
    </>
  );
}
