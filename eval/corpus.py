"""Build the test projects and prove their answer keys.

python3 -I eval/corpus.py            validate every project under eval/corpus
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent / "corpus"
IGNORED = "__pycache__/\n*.pyc\n.venv/\nnode_modules/\n"
JUNK = shutil.ignore_patterns("__pycache__", "*.pyc")


def load(folder):
    folder = pathlib.Path(folder)
    key = json.loads((folder / "key.json").read_text())
    key["folder"] = folder
    return key


def find(project_id, root=ROOT):
    hits = [p for p in pathlib.Path(root).glob(f"*/{project_id}") if (p / "key.json").exists() or (p / "sealed.json").exists()]
    if len(hits) != 1:
        raise SystemExit(f"{project_id}: found {len(hits)} projects")
    if (hits[0] / "key.json").exists():
        return load(hits[0])
    return {**json.loads((hits[0] / "sealed.json").read_text()), "folder": hits[0]}     # enough to run it, not to grade it


def lines_of(key, file, anchor, span=1):
    """Line range of an anchor, which must occur exactly once in the project's file."""
    lines = (key["folder"] / "project" / file).read_text().splitlines()
    at = [i for i, line in enumerate(lines, 1) if anchor in line]
    if len(at) != 1:
        raise ValueError(f"{key['id']} {file}: anchor occurs {len(at)} times: {anchor}")
    return at[0], at[0] + span - 1


def places(key, item):
    """Every (file, first line, last line) that points at a defect or decoy."""
    spots = [(item["file"], *lines_of(key, item["file"], item["anchor"], item.get("span", 1)))]
    return spots + [(f, *lines_of(key, f, a)) for f, a in item.get("also", [])]


def build(key, dest, fixed=False, installed_from=None):
    """Copy a project to dest and install it offline. `installed_from` points the Python install elsewhere."""
    dest = pathlib.Path(dest)
    shutil.copytree(key["folder"] / "project", dest, ignore=JUNK)
    if fixed and (key["folder"] / "fixed").exists():     # git drops the empty folder of a project with nothing to fix
        shutil.copytree(key["folder"] / "fixed", dest, dirs_exist_ok=True, ignore=JUNK)
    (dest / ".gitignore").write_text(IGNORED)
    for link, target in key.get("links", {}).items():
        path = dest / link
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(os.path.relpath(dest / target, path.parent))
    if key.get("venv"):
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", dest / ".venv"], check=True)
        site = next((dest / ".venv").glob("lib/python*/site-packages"))
        (site / "installed.pth").write_text(str((installed_from or dest).resolve() / key["venv"]) + "\n")
    return dest


def clean_env(home):
    """No inherited secrets: only PATH, a temporary home and tool caches."""
    env = {"PATH": os.environ["PATH"], "HOME": str(home), "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}
    env["GOCACHE"] = os.environ.get("GOCACHE") or str(pathlib.Path(tempfile.gettempdir()) / "slopcheck-gocache")
    env["GOFLAGS"] = "-mod=mod"
    env["GOPROXY"] = "off"
    return env


def run(cmd, cwd, home, timeout=120):
    done = subprocess.run(cmd, cwd=cwd, env=clean_env(home), capture_output=True, text=True, timeout=timeout)
    return done.returncode, done.stdout + done.stderr


def replace_once(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError(f"{path.name}: {text.count(old)} matches for {old!r}")
    path.write_text(text.replace(old, new))


def check_defect(key, defect, work):
    """Problems with one defect's proof; an empty list means it is proven."""
    problems, results = [], {}
    for fixed in (False, True):
        dest = build(key, work / f"{defect['id']}-{'fixed' if fixed else 'project'}", fixed)
        if "mutant" in defect:
            m = defect["mutant"]
            replace_once(dest / m["file"], m["old"], m["new"])
            cmd = key["suite"]
        else:
            for name in defect["check"]:
                shutil.copy(key["folder"] / "hidden" / name, dest / name)
            cmd = defect["run"]
        results[fixed], output = run(cmd, dest, work)
        if fixed and (results[fixed] != 0) != ("mutant" in defect):
            problems.append(f"{defect['id']}: wrong result on the fixed twin: {output[-300:]}")
    if "mutant" in defect and results[False] != 0:
        problems.append(f"{defect['id']}: the weak test caught the mutant")
    if "mutant" not in defect and results[False] == 0:
        problems.append(f"{defect['id']}: hidden check passes on the project")
    return problems


def validate(key):
    problems = [f"{d['id']}: a false claim needs its claim text" for d in key["defects"]
                if (d["type"] == "false claim") != bool(d.get("claim"))]
    for item in key["defects"] + key["decoys"]:
        try:
            places(key, item)
        except ValueError as error:
            problems.append(str(error))
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        for fixed in (False, True):
            code, output = run(key["suite"], build(key, work / f"suite-{fixed}", fixed), work)
            if (code == 0) != key["runnable"]:
                problems.append(f"{key['id']}: suite exit {code}, fixed={fixed}: {output[-300:]}")
        with ThreadPoolExecutor(4) as pool:
            for found in pool.map(lambda d: check_defect(key, d, work), key["defects"]):
                problems += found
    return problems


if __name__ == "__main__":
    folders = sorted(p.parent for p in ROOT.glob("*/*/project"))
    bad = [f"{f.name}: no key.json" for f in folders if not (f / "key.json").exists() and not (f / "sealed.json").exists()]
    if not folders:
        bad = [f"no projects under {ROOT}"]
    for path in sorted(ROOT.glob("*/*/key.json")):
        key = load(path.parent)
        found = validate(key)
        bad += found
        print(f"{key['id']}: {len(key['defects'])} defects, {len(key['decoys'])} decoys, {'ok' if not found else 'FAILED'}")
    print(*(f"{f.name}: answers are sealed, not checked" for f in folders if not (f / "key.json").exists()), sep="\n")
    print("\n".join(bad))
    sys.exit(bool(bad))
