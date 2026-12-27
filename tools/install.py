"""Install Research Discovery on one local host. Requires Python 3.11."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
NAME = "research-discovery"
UPSTREAM = ("idea-spark", "paper-search", "scoop-check")
NAMES = (NAME, *UPSTREAM)
REV = "e1aa159942687f5828b935eace36c02fb64ad7f3"
ARCHIVE = f"https://codeload.github.com/microsoft/ResearchStudio/tar.gz/{REV}"
SHA256 = "cb547f9e7dbe147ddb569abc4df45b649fcf3183291789e0f071ba0c47233b81"
HOSTS = {
    "codex": ('${CODEX_HOME:-$HOME/.codex}/skills', "Codex"),
    "claude-code": ('${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills', "Claude Code"),
    "antigravity": ("$HOME/.gemini/config/skills", "Google Antigravity"),
}


def destination(target):
    if target == "antigravity":
        return Path.home() / ".gemini/config/skills"
    var, default = ("CODEX_HOME", ".codex") if target == "codex" else ("CLAUDE_CONFIG_DIR", ".claude")
    home = Path(os.getenv(var) or Path.home() / default)
    if not home.is_absolute():
        raise ValueError(f"{var} must be an absolute path")
    return home / "skills"


def download(cache):
    path = cache / f"{REV}.tar.gz"
    if path.exists():
        data = path.read_bytes()
    else:
        with urllib.request.urlopen(ARCHIVE, timeout=90) as response:
            data = response.read(32_000_000)
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError(f"Microsoft archive checksum mismatch. Inspect {path}")
    if not path.exists():
        with tempfile.NamedTemporaryFile(dir=cache, delete=False) as tmp:
            tmp.write(data)
        os.replace(tmp.name, path)
    return data


def unpack(data, stage):
    prefix = f"ResearchStudio-{REV}/"
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        notice = tar.extractfile(prefix + "LICENSE").read()
        for member in tar:
            if not member.name.startswith(prefix + "ResearchStudio-Idea/skills/"):
                continue
            parts = PurePosixPath(member.name).parts[3:]
            if not parts or member.isdir():
                continue
            skill = parts[0].replace("_", "-")
            if skill not in UPSTREAM:
                continue
            if not member.isfile() or ".." in parts or len(parts) < 2:
                raise ValueError("Unsafe upstream archive entry")
            dest = stage.joinpath(skill, *parts[1:])
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as f:
                shutil.copyfileobj(tar.extractfile(member), f)
            if member.mode & 0o111:
                dest.chmod(0o755)
    for name in UPSTREAM:
        (stage / name / "LICENSE").write_bytes(notice)


def prepare(stage, target, data):
    unpack(data, stage)
    shutil.copytree(ROOT / "skills" / NAME, stage / NAME,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".env*", ".DS_Store"))
    shutil.copy2(ROOT / "LICENSE", stage / NAME / "LICENSE")
    if target != "codex":
        (stage / NAME / "agents/openai.yaml").unlink()
        (stage / NAME / "agents").rmdir()
    path, host = HOSTS[target]
    for name in NAMES:
        file = stage / name / "SKILL.md"
        header, body = file.read_text(encoding="utf-8").split("\n---\n", 1)
        if f"name: {name}" not in header:
            raise ValueError(f"Unexpected upstream name for {name}")
        setup = f'''
## {host} runtime

In every fresh shell use the following setup. Keep work in the current investigation directory.

```bash
SKILLS="{path}"
SKILL_DIR="$SKILLS/{name}"
export PATH="$HOME/.local/share/research-discovery/venv/bin:$PATH"
export CLAUDE_PROJECT_DIR="$PWD"
```

'''
        body = body.replace('${CLAUDE_PROJECT_DIR}/skills/paper_search/', '$SKILLS/paper-search/')
        body = body.replace('`.claude/skills/`', '`$SKILLS/paper-search/`')
        body = body.replace('   scripts/fetch_paper.sh "', '   bash "$SKILL_DIR/scripts/fetch_paper.sh" "')
        file.write_text(header + "\n---\n" + setup + body, encoding="utf-8")


def setup_python(base):
    venv = base / "venv"
    if not (venv / "pyvenv.cfg").is_file():
        if venv.exists():
            raise ValueError(f"Unrecognized environment at {venv}")
        subprocess.run([sys.executable, "-I", "-m", "venv", venv], check=True)
    py = venv / "bin/python3"
    subprocess.run([py, "-I", "-m", "pip", "install", "--disable-pip-version-check",
                    "-q", "-r", ROOT / "requirements.txt"], check=True)
    subprocess.run([py, "-I", "-m", "pip", "check"], check=True)
    subprocess.run([py, "-B", ROOT / "skills" / NAME / "scripts/install_models.py"], check=True)


def check(skills, base):
    py = base / "venv/bin/python3"
    for name in NAMES:
        if not (skills / name / "SKILL.md").is_file():
            raise ValueError(f"Missing {name} in {skills}")
    scripts = skills / NAME / "scripts"
    with tempfile.TemporaryDirectory() as tmp:
        def run(*args):
            return subprocess.run([py, "-B", *args], cwd=tmp, check=True,
                                  text=True, stdout=subprocess.PIPE).stdout
        run("-c", "import bs4, feedparser, openreview, pymupdf, requests")
        run(skills / "paper-search/scripts/search_papers.py", "--help")
        run(skills / "idea-spark/scripts/run.py", "--help")
        subprocess.run(["bash", "-n", skills / "scoop-check/scripts/fetch_paper.sh"], check=True)
        pool = Path(tmp) / "pool.json"
        pool.write_text('[{"title":"Crop yields"},{"title":"Radar odometry"}]')
        result = json.loads(run(scripts / "retrieve.py", pool, "--query", "radar odometry", "--mode", "hybrid"))
        if result[0]["original_rank"] != 2 or result[0]["retrieval_mode"] != "hybrid":
            raise ValueError("Hybrid retrieval check failed")
        work = Path(run(scripts / "discovery.py", "start", "--work", tmp, "--count", "1").strip())
        if "c01" not in run(scripts / "discovery.py", "report", work / "evidence.json"):
            raise ValueError("Report check failed")
    print("Checked all four skills, Python imports, hybrid inference and report generation.")


def preflight(skills, upgrade):
    for name in NAMES:
        dest = skills / name
        if dest.is_symlink():
            raise ValueError(f"Refusing to replace a symlink at {dest}")
        if not dest.exists():
            continue
        if not upgrade:
            raise ValueError(f"{dest} exists. Review it first, then use --upgrade to back up and replace all four skills.")
        if not (dest / "SKILL.md").is_file() or any(dest.rglob(".env*")):
            raise ValueError(f"Preserve local files or credentials before updating {dest}")


def publish(stage, skills, upgrade):
    preflight(skills, upgrade)
    backup = None
    moved, added = [], []
    try:
        for name in NAMES:
            dest = skills / name
            if dest.exists():
                if backup is None:
                    backup = Path(tempfile.mkdtemp(prefix="rd-backup-", dir=skills.parent))
                    print(f"Previous skills saved under {backup}")
                dest.rename(backup / name)
                moved.append(name)
            (stage / name).rename(dest)
            added.append(name)
    except BaseException:
        for name in reversed(added):
            (skills / name).rename(stage / name)
        for name in reversed(moved):
            (backup / name).rename(skills / name)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=HOSTS, required=True)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="check an existing installation without downloads")
    modes.add_argument("--dry-run", action="store_true", help="show paths only")
    modes.add_argument("--upgrade", action="store_true", help="back up and replace existing skill folders")
    args = parser.parse_args()
    skills = destination(args.target)
    base = Path.home() / ".local/share/research-discovery"
    print(f"Host: {args.target}\nSkills: {skills}\nShared runtime: {base}\nFolders: {', '.join(NAMES)}", flush=True)
    if args.dry_run:
        return
    if sys.version_info[:2] != (3, 11):
        parser.error("Use Python 3.11, e.g. PYTHON=/path/to/python3.11 ./install.sh ...")
    if args.check:
        return check(skills, base)
    preflight(skills, args.upgrade)
    base.mkdir(parents=True, exist_ok=True, mode=0o700)
    skills.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=skills.parent, prefix=".rd-stage-") as folder:
        stage = Path(folder)
        prepare(stage, args.target, download(base))
        setup_python(base)
        check(stage, base)
        publish(stage, skills, args.upgrade)
    print(f"Installed for {HOSTS[args.target][1]}. Start a new session.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError, tarfile.TarError) as err:
        sys.exit(f"Installation failed: {err}")
