"""Exercise the installer with isolated home and project directories."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
CLIENTS = (".agents/skills", ".claude/skills")


class InstallTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(prefix="skill install ")
        self.addCleanup(work.cleanup)
        self.home = Path(work.name)
        self.names = {p.parent.name for p in SKILLS.glob("*/SKILL.md")}

    def install(self, *options, check=True):
        return subprocess.run(
            [ROOT / "install_skills.sh", *options],
            cwd=self.home,
            env={**os.environ, "HOME": str(self.home)},
            capture_output=True,
            text=True,
            check=check,
        )

    def assert_installation(self, directory):
        self.assertEqual({p.name for p in directory.iterdir()}, self.names)
        for name in self.names:
            path = directory / name
            self.assertTrue(path.is_symlink())
            self.assertEqual(path.resolve(), SKILLS / name)
            manifest = (path / "SKILL.md").read_text()
            self.assertIn(f"\nname: {name}\n", manifest.split("\n---\n", 1)[0] + "\n")
            if "<SHARED_DIR>" in manifest:
                shared = path.resolve().parent / "_shared"
                self.assertTrue((shared / "scripts/triage_reports.py").is_file())

    def test_repo_and_legacy_links(self):
        for client in CLIENTS:
            self.assertEqual((ROOT / client).resolve(), SKILLS)
        legacy = self.home / ".claude/skills/clang-tidy-review"
        legacy.parent.mkdir(parents=True)
        old = ROOT / ".claude/skills/clang-tidy-review"
        legacy.symlink_to(old)
        self.install()
        self.install()
        self.assertEqual(os.readlink(legacy), str(old))
        for client in CLIENTS:
            self.assert_installation(self.home / client)

    def test_single_client_project(self):
        project = self.home / "llvm project"
        project.mkdir()
        self.install("--project", project, "--codex")
        self.assert_installation(project / CLIENTS[0])
        self.assertFalse((project / ".claude").exists())
        self.install("--claude", "--project", project)
        self.assert_installation(project / CLIENTS[1])
        for client in CLIENTS:
            self.assertFalse((self.home / client).exists())

    def test_conflict_preserves_both_clients(self):
        target = self.home / ".claude/skills/clang-tidy-review"
        target.parent.mkdir(parents=True)
        target.symlink_to("missing")
        result = self.install(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(str(target), result.stderr)
        self.assertEqual(os.readlink(target), "missing")
        self.assertFalse((self.home / ".agents").exists())


if __name__ == "__main__":
    unittest.main()
