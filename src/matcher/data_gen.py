"""Deterministic synthetic dataset generator for resume-matcher-ai."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

DEFAULT_SEED = 42
CANDIDATE_COUNT = 300
JOB_COUNT = 60
OUTCOME_COUNT = 1200

CITIES = [
    "Lahore",
    "Karachi",
    "Islamabad",
    "Rawalpindi",
    "Faisalabad",
    "Multan",
    "Nankana Sahib",
    "Remote",
]

JOB_TITLES = [
    "Junior Backend Engineer",
    "Flutter Mobile Developer",
    "Full Stack Developer",
    "Machine Learning Engineer",
    "Data Engineer",
    "UI/UX & Frontend Engineer",
    "DevOps & Cloud Engineer",
    "API Platform Engineer",
]

SKILL_VARIANTS: dict[str, list[str]] = {
    "python": ["Python", "python ", "PYTHON", "py"],
    "fastapi": ["FastAPI", "fastapi", "Fast Api"],
    "pydantic": ["Pydantic", "pydantic v2", "pydantic"],
    "scikit-learn": ["scikit-learn", "sklearn", "Scikit-Learn"],
    "sql": ["SQL", "sql ", "PostgreSQL", "MySQL"],
    "docker": ["Docker", "docker", "Docker Compose"],
    "git": ["Git", "git", "GitHub"],
    "flutter": ["Flutter", "flutter", "Dart / Flutter"],
    "react": ["React", "React.js", "reactjs"],
    "node": ["Node.js", "NodeJS", "nodejs ", "node.js"],
    "pytorch": ["PyTorch", "pytorch", "Torch"],
    "nlp": ["NLP", "nlp", "LLM / RAG"],
}

CANONICAL_SKILLS = list(SKILL_VARIANTS.keys())


def _iso_after_days(base: datetime, offset_days: float) -> str:
    dt = base + timedelta(days=offset_days)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def generate_dataset(
    seed: int = DEFAULT_SEED,
    output_dir: Path = Path("data/synthetic"),
    num_candidates: int = CANDIDATE_COUNT,
    num_jobs: int = JOB_COUNT,
    num_outcomes: int = OUTCOME_COUNT,
) -> dict[str, Path]:
    """Generate byte-identical synthetic JSONL datasets for candidates, jobs, and outcomes."""
    rng = random.Random(seed)
    base_time = datetime(2026, 6, 1, 0, 0, 0, tzinfo=timezone.utc)
    window_days = 180.0

    candidates: list[dict[str, Any]] = []
    candidate_canonical_map: dict[str, set[str]] = {}
    for i in range(1, num_candidates + 1):
        cid = f"cand_{i:04d}"
        city = rng.choice(CITIES)
        is_fresh_grad = rng.random() < 0.22
        years_exp = 0 if is_fresh_grad else rng.randint(1, 8)

        if rng.random() < 0.12:
            chosen_canonicals = rng.sample(CANONICAL_SKILLS, k=rng.randint(1, 2))
        else:
            chosen_canonicals = rng.sample(CANONICAL_SKILLS, k=rng.randint(3, 6))

        raw_skills = [rng.choice(SKILL_VARIANTS[c]) for c in chosen_canonicals]
        rng.shuffle(raw_skills)
        candidate_canonical_map[cid] = set(chosen_canonicals)

        if is_fresh_grad:
            resume_text = (
                f"Recent CS/IT graduate based in {city}. "
                f"Hands-on academic projects using {', '.join(raw_skills)}."
            )
        else:
            resume_text = (
                f"{years_exp} years building software systems in {city}. "
                f"Core stack includes {', '.join(raw_skills)}."
            )

        candidates.append(
            {
                "candidate_id": cid,
                "city": city,
                "years_exp": years_exp,
                "raw_skills": raw_skills,
                "resume_text": resume_text,
            }
        )

    jobs: list[dict[str, Any]] = []
    job_skill_map: dict[str, tuple[set[str], set[str]]] = {}
    for j in range(1, num_jobs + 1):
        jid = f"job_{j:04d}"
        title = rng.choice(JOB_TITLES)
        req_canon = rng.sample(CANONICAL_SKILLS, k=rng.randint(2, 4))
        remaining = [s for s in CANONICAL_SKILLS if s not in req_canon]
        pref_canon = rng.sample(remaining, k=rng.randint(1, 3))

        required_skills = [rng.choice(SKILL_VARIANTS[c]) for c in req_canon]
        preferred_skills = [rng.choice(SKILL_VARIANTS[c]) for c in pref_canon]
        created_offset = rng.uniform(0.0, window_days - 14.0)
        created_at = _iso_after_days(base_time, created_offset)

        job_skill_map[jid] = (set(req_canon), set(pref_canon))
        jobs.append(
            {
                "job_id": jid,
                "title": title,
                "required_skills": required_skills,
                "preferred_skills": preferred_skills,
                "created_at": created_at,
            }
        )

    outcomes: list[dict[str, Any]] = []
    candidate_ids = [c["candidate_id"] for c in candidates]
    job_lookup = {j["job_id"]: j for j in jobs}
    job_ids = list(job_lookup.keys())

    for _ in range(num_outcomes):
        cid = rng.choice(candidate_ids)
        jid = rng.choice(job_ids)
        job_created = datetime.fromisoformat(job_lookup[jid]["created_at"].replace("Z", "+00:00"))
        max_days = max(1.0, (base_time + timedelta(days=window_days) - job_created).total_seconds() / 86400.0)
        applied_at = _iso_after_days(job_created, rng.uniform(0.1, min(45.0, max_days)))

        req_set, pref_set = job_skill_map[jid]
        cand_set = candidate_canonical_map[cid]
        overlap = len(req_set & cand_set) + 0.5 * len(pref_set & cand_set)
        shortlist_prob = min(0.9, max(0.05, 0.15 + 0.22 * overlap))
        shortlisted = 1 if rng.random() < shortlist_prob else 0

        outcomes.append(
            {
                "candidate_id": cid,
                "job_id": jid,
                "applied_at": applied_at,
                "shortlisted": shortlisted,
            }
        )

    outcomes.sort(key=lambda r: (r["applied_at"], r["candidate_id"], r["job_id"]))

    paths = {
        "candidates": output_dir / "candidates.jsonl",
        "jobs": output_dir / "jobs.jsonl",
        "outcomes": output_dir / "outcomes.jsonl",
    }
    _write_jsonl(paths["candidates"], candidates)
    _write_jsonl(paths["jobs"], jobs)
    _write_jsonl(paths["outcomes"], outcomes)
    return paths


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate deterministic synthetic dataset.")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--output-dir", type=Path, default=Path("data/synthetic"))
    args = parser.parse_args()

    paths = generate_dataset(seed=args.seed, output_dir=args.output_dir)
    for name, path in paths.items():
        print(f"{name}: {path} (sha256={file_sha256(path)[:12]}...)")


if __name__ == "__main__":
    main()