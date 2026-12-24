from pathlib import Path
from matcher.data_gen import file_sha256, generate_dataset


def test_deterministic_seed_42(tmp_path: Path) -> None:
    dir_a = tmp_path / "run_a"
    dir_b = tmp_path / "run_b"

    paths_a = generate_dataset(seed=42, output_dir=dir_a)
    paths_b = generate_dataset(seed=42, output_dir=dir_b)

    for key in ("candidates", "jobs", "outcomes"):
        assert paths_a[key].read_bytes() == paths_b[key].read_bytes()
        assert file_sha256(paths_a[key]) == file_sha256(paths_b[key])


def test_schema_and_counts(tmp_path: Path) -> None:
    paths = generate_dataset(seed=42, output_dir=tmp_path)

    candidates = paths["candidates"].read_text(encoding="utf-8").strip().splitlines()
    jobs = paths["jobs"].read_text(encoding="utf-8").strip().splitlines()
    outcomes = paths["outcomes"].read_text(encoding="utf-8").strip().splitlines()

    assert len(candidates) == 300
    assert len(jobs) == 60
    assert len(outcomes) == 1200