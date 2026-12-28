"""Save or compare matcher results to prove an optimization changed nothing.
    python -m tools.snapshot save before
    python -m tools.snapshot compare before after
Extra inputs go in tools/fixtures/: resumes as .txt or .pdf, job descriptions as jd_*.txt
"""
import json
import sys
from pathlib import Path

from app.services import matcher
from app.services.resume_parser import extract_text
from app.services.skill_extractor import extract_skills

HERE = Path(__file__).resolve().parent
OUT = HERE / "snapshots"
JD = ("We are hiring a Backend Developer. You will build REST APIs in Python and Flask, design MySQL schemas, "
      "write SQL queries, containerize services with Docker, deploy on AWS and set up CI/CD pipelines. "
      "Experience with Git, Redis and testing is a plus.")


def read(path):
    if path.suffix.lower() == ".pdf":
        with open(path, "rb") as f:
            return extract_text(f)
    return path.read_text(encoding="utf-8")


def inputs():
    resumes = {"sample": (HERE.parent / "data" / "sample_resume.txt").read_text(encoding="utf-8")}
    jds = {"builtin_jd": JD}
    fixtures = HERE / "fixtures"
    for p in sorted(fixtures.iterdir()) if fixtures.exists() else []:
        if p.name.startswith("jd_") and p.suffix == ".txt":
            jds[p.stem] = read(p)
        elif p.suffix.lower() in (".txt", ".pdf"):
            resumes[p.stem] = read(p)
    return resumes, jds


def collect():
    resumes, jds = inputs()
    roles = matcher.list_roles()
    out = {}
    for rname, text in resumes.items():
        skills = extract_skills(text)
        out[f"{rname} | skills"] = sorted(skills)
        for role in roles:
            out[f"{rname} | score_role | {role}"] = matcher.score_role(text, skills, role)
        out[f"{rname} | analyze | {roles[0]}"] = matcher.analyze(text, roles[0])
        for jname, jd in jds.items():
            out[f"{rname} | analyze_jd | {jname}"] = matcher.analyze_jd(text, jd)
    return out


def diff(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                yield f"{path}/{k}: only in one file"
            else:
                yield from diff(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            yield from diff(x, y, f"{path}[{i}]")
    elif a != b:
        yield f"{path}: {a!r} != {b!r}"


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "save" and len(sys.argv) == 3:
        OUT.mkdir(exist_ok=True)
        data = collect()
        (OUT / f"{sys.argv[2]}.json").write_text(
            json.dumps(data, indent=1, sort_keys=True, default=str),
            encoding="utf-8"
        )
        print(f"Saved {len(data)} results to tools/snapshots/{sys.argv[2]}.json")
    elif cmd == "compare" and len(sys.argv) == 4:
        a, b = (
            json.loads((OUT / f"{n}.json").read_text(encoding="utf-8"))
            for n in sys.argv[2:4]
        )
        problems = list(diff(a, b))
        print(f"{len(a)} results compared." if not problems else f"{len(problems)} DIFFERENCES:")
        for p in problems[:25]:
            print("  ", p)
        print("IDENTICAL" if not problems else "NOT identical")
        sys.exit(1 if problems else 0)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
