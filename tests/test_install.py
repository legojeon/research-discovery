"""Offline regression tests with synthetic skill folders and a local archive."""
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import install


def archive(extra=None):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as tar:
        files = {"LICENSE": b"External license"}
        for name in install.UPSTREAM:
            location = name.replace("-", "_")
            files[f"ResearchStudio-Idea/skills/{location}/SKILL.md"] = (
                f"---\nname: {name}\n---\nExample\n".encode()
            )
        if extra:
            files[extra] = b"invalid"
        for relative, contents in files.items():
            member = tarfile.TarInfo(f"ResearchStudio-{install.REV}/{relative}")
            member.size = len(contents)
            tar.addfile(member, io.BytesIO(contents))
    return data.getvalue()


class InstallationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="test rd ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, HOME=str(self.root), CODEX_HOME="", CLAUDE_CONFIG_DIR="")
        env.start()
        self.addCleanup(env.stop)

    def test_host_paths(self):
        for target, folder in (("codex", ".codex"), ("claude-code", ".claude"),
                               ("antigravity", ".gemini/config")):
            self.assertEqual(install.destination(target), self.root / folder / "skills")
        with patch.dict(os.environ, CODEX_HOME="relative"):
            with self.assertRaises(ValueError):
                install.destination("codex")

    def test_dry_run_writes_nothing(self):
        for host in install.HOSTS:
            result = subprocess.check_output([ROOT / "install.sh", "--target", host, "--dry-run"],
                                             env=dict(os.environ, PYTHON=sys.executable), text=True)
            self.assertIn(str(install.destination(host)), result)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_installed_layout(self):
        for host in install.HOSTS:
            stage = self.root / host
            install.prepare(stage, host, archive())
            for name in install.NAMES:
                body = (stage / name / "SKILL.md").read_text()
                self.assertIn(install.HOSTS[host][0], body)
                self.assertIn('SKILL_DIR="$SKILLS/' + name + '"', body)
                self.assertTrue((stage / name / "LICENSE").is_file())
            self.assertEqual((stage / install.NAME / "agents/openai.yaml").exists(), host == "codex")

    def test_path_traversal_rejected(self):
        with self.assertRaises(ValueError):
            install.unpack(archive("ResearchStudio-Idea/skills/idea_spark/../../outside"),
                           self.root / "staging")
        self.assertFalse((self.root / "outside").exists())

    def test_reject_changed_cache(self):
        (self.root / f"{install.REV}.tar.gz").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "checksum"):
            install.download(self.root)

    def test_protect_existing_credentials_and_symlinks(self):
        dest = self.root / "idea-spark"
        dest.mkdir()
        (dest / "SKILL.md").touch()
        with self.assertRaises(ValueError):
            install.preflight(self.root, False)
        install.preflight(self.root, True)
        (dest / ".env").touch()
        with self.assertRaises(ValueError):
            install.preflight(self.root, True)
        (self.root / install.NAME).symlink_to(dest)
        with self.assertRaisesRegex(ValueError, "symlink"):
            install.preflight(self.root, True)

    def test_rollback_and_keep_unrelated_files(self):
        skills = self.root / "skills"
        skills.mkdir()
        (skills / ".env").write_text("fixture")
        for name in install.NAMES:
            (skills / name).mkdir()
            (skills / name / "SKILL.md").write_text("original")
        stage = self.root / "new"
        (stage / install.NAME).mkdir(parents=True)
        with self.assertRaises(FileNotFoundError):
            install.publish(stage, skills, True)
        for name in install.NAMES:
            self.assertEqual((skills / name / "SKILL.md").read_text(), "original")
        self.assertEqual((skills / ".env").read_text(), "fixture")
