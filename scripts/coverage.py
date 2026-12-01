"""Coverage check: run the plain-language engine over public HA configs.

Usage:
    python scripts/coverage.py <corpus_dir> [--min-complete 99] [--min-clean 78]
    python scripts/coverage.py --clone <corpus_dir>   # fetch the corpus first

The corpus is cloned from public GitHub repositories at run time and never
committed. Only YAML is read; nothing from the corpus is executed.
"""

from __future__ import annotations

from collections import Counter
import importlib.util
import json
from pathlib import Path
import sys

import yaml


class Loader(yaml.SafeLoader):
    pass


def _any_tag(loader, suffix, node):  # !include, !secret, !input, ...
    if isinstance(node, yaml.ScalarNode):
        return f"<{suffix}:{loader.construct_scalar(node)}>"
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node, deep=True)
    return loader.construct_mapping(node, deep=True)


Loader.add_multi_constructor("!", _any_tag)


def looks_like_automation(obj) -> bool:
    return (
        isinstance(obj, dict)
        and any(k in obj for k in ("trigger", "triggers"))
        and any(k in obj for k in ("action", "actions"))
    )


def walk(obj, out):
    if looks_like_automation(obj):
        out.append(obj)
        return
    if isinstance(obj, dict):
        for v in obj.values():
            walk(v, out)
    elif isinstance(obj, list):
        for v in obj:
            walk(v, out)


def collect(corpus: Path):
    found = []
    for path in corpus.rglob("*.yaml"):
        if any(p in path.parts for p in (".git", "tests", "node_modules", ".github")):
            continue
        if "home-assistant_core" in path.parts and "blueprints" not in path.parts:
            continue
        try:
            if path.stat().st_size > 2_000_000:
                continue
            data = yaml.load(path.read_text(encoding="utf-8", errors="replace"), Loader=Loader)
        except Exception:
            continue
        items = []
        walk(data, items)
        for item in items:
            found.append((str(path.relative_to(corpus)), item))
    return found


REPOS = [
    "frenck/home-assistant-config",
    "geekofweek/homeassistant",
    "jazzyisj/home-assistant-config",
    "bachya/smart-home",
    "dale3h/homeassistant-config",
    "kylegordon/home-assistant-config",
    "mf-social/Home-Assistant",
    "EPMatt/awesome-ha-blueprints",
    "Burningstone91/smart-home-setup",
]
ENGINE = Path(__file__).parents[1] / "custom_components" / "home_manual" / "explain.py"


def clone(target: Path) -> None:
    import subprocess

    target.mkdir(parents=True, exist_ok=True)
    for repo in REPOS:
        dest = target / repo.replace("/", "_")
        if dest.exists():
            continue
        subprocess.run(
            [
                "git",
                "clone",
                "-q",
                "--depth",
                "1",
                "--filter=blob:limit=1m",
                f"https://github.com/{repo}",
                str(dest),
            ],
            check=False,
        )


def _arg(name: str, default: float) -> float:
    return float(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def main() -> None:
    if sys.argv[1] == "--clone":
        clone(Path(sys.argv[2]))
        return
    corpus, engine = Path(sys.argv[1]), ENGINE
    dump = int(sys.argv[sys.argv.index("--dump") + 1]) if "--dump" in sys.argv else 0
    spec = importlib.util.spec_from_file_location("hm_explain", engine)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["hm_explain"] = mod
    spec.loader.exec_module(mod)

    autos = collect(corpus)
    lookup = mod.Lookup()
    total = complete = clean = crashed = 0
    unknown, partial, crashes = Counter(), Counter(), Counter()
    per_repo = Counter()
    samples = []
    for source, cfg in autos:
        total += 1
        repo = source.split("/")[0]
        try:
            res = mod.explain(cfg, lookup, "de")
        except Exception as err:
            crashed += 1
            crashes[f"{type(err).__name__}: {err}"[:120]] += 1
            continue
        if res.complete:
            complete += 1
            per_repo[repo] += 1
            if not res.partial:
                clean += 1
        unknown.update(res.unknown)
        partial.update(res.partial)
        if dump and len(samples) < dump:
            samples.append((source, cfg.get("alias"), [vars(r) for r in res.rules]))

    print(f"automations: {total}")
    print(f"complete:    {complete} ({complete / total:.1%})")
    print(f"clean:       {clean} ({clean / total:.1%})  (no rough parts)")
    print(f"crashed:     {crashed}")
    print("\nTOP unknown:")
    for k, v in unknown.most_common(40):
        print(f"  {v:5}  {k}")
    print("\nTOP partial:")
    for k, v in partial.most_common(25):
        print(f"  {v:5}  {k}")
    if crashes:
        print("\nCRASHES:")
        for k, v in crashes.most_common(15):
            print(f"  {v:5}  {k}")
    if samples:
        print("\nSAMPLES:")
        for s in samples:
            print(json.dumps(s, ensure_ascii=False))

    min_complete, min_clean = _arg("--min-complete", 0), _arg("--min-clean", 0)
    failed = []
    if total == 0:
        failed.append("no automations found")
    elif complete / total * 100 < min_complete:
        failed.append(f"complete {complete / total:.1%} < {min_complete}%")
    if total and clean / total * 100 < min_clean:
        failed.append(f"clean {clean / total:.1%} < {min_clean}%")
    if crashed:
        failed.append(f"{crashed} crashes")
    if failed:
        print("\nCOVERAGE CHECK FAILED: " + "; ".join(failed))
        sys.exit(1)
    print("\nCoverage check passed.")


if __name__ == "__main__":
    main()
