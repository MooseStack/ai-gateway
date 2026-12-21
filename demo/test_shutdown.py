"""Exercise shutdown against a fake Podman without touching real containers."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
VOLUMES = ["gateway-litellm-db-data", "gateway-bifrost-data"]
CONTAINERS = [
    "gateway-litellm", "gateway-litellm-db", "gateway-praxis",
    "gateway-bifrost", "gateway-demo-backend", "gateway-chat-1-api",
    "gateway-model-chat-2", "gateway-model-asr", "gateway-model-chat-1", "gateway-model-embedding",
    "gateway-instruct-api", "gateway-model-instruct", "gateway-model-large", "gateway-model-audio",
    "gateway-keyed-litellm", "gateway-keyed-praxis", "gateway-keyed-bifrost",
]


class ShutdownTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        (self.work / "scripts").mkdir()
        shutil.copy(ROOT / "podman-down.sh", self.work)
        shutil.copy(ROOT / "scripts/common.sh", self.work / "scripts")
        self.state_path = self.work / "state.json"
        self.state_path.write_text(json.dumps({
            "containers": CONTAINERS, "volumes": VOLUMES, "calls": [],
        }))
        podman = self.work / "podman"
        podman.write_text(f"#!{sys.executable}\n" + '''
import json
import os
from pathlib import Path
import sys

path = Path(os.environ["PODMAN_TEST_STATE"])
state = json.loads(path.read_text())
args = sys.argv[1:]
state["calls"].append(args)
status = 0
if args[0] in ("container", "volume"):
    kind = "containers" if args[0] == "container" else "volumes"
    if args[1] == "exists":
        status = 0 if args[2] in state[kind] else 1
    elif args[1] == "rm":
        if os.environ.get("FAIL_VOLUME_RM"):
            print("volume removal failed", file=sys.stderr)
            status = 42
        else:
            state[kind].remove(args[2])
elif args[:2] == ["rm", "-f"]:
    state["containers"].remove(args[2])
if args[0] == "rm" or args[1] == "rm":
    print("raw podman output")
path.write_text(json.dumps(state))
sys.exit(status)
''')
        podman.chmod(0o755)

    def run_shutdown(self, *args, fail_volume=False):
        env = dict(os.environ, PATH=f"{self.work}:{os.environ['PATH']}",
                   PODMAN_TEST_STATE=str(self.state_path))
        if fail_volume:
            env["FAIL_VOLUME_RM"] = "1"
        result = subprocess.run(
            ["bash", str(self.work / "podman-down.sh"), *args],
            env=env, capture_output=True, text=True,
        )
        self.assertNotIn("raw podman output", result.stdout)
        return result, json.loads(self.state_path.read_text())

    def test_normal_shutdown_preserves_volumes(self):
        result, state = self.run_shutdown()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(state["volumes"], VOLUMES)
        self.assertEqual(state["containers"], [])
        self.assertFalse(any(call[0] == "volume" for call in state["calls"]))

    def test_purge_all_removes_volumes_after_containers(self):
        result, state = self.run_shutdown("--purge")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(state["volumes"], [])
        self.assertEqual(state["containers"], [])
        for container, volume in (("gateway-litellm-db", VOLUMES[0]),
                                  ("gateway-bifrost", VOLUMES[1])):
            self.assertLess(state["calls"].index(["rm", "-f", container]),
                            state["calls"].index(["volume", "rm", volume]))

    def test_targeted_purge_accepts_either_flag_position(self):
        for args in (("litellm", "--purge"), ("--purge", "bifrost")):
            with self.subTest(args=args):
                self.state_path.write_text(json.dumps({
                    "containers": CONTAINERS, "volumes": VOLUMES, "calls": [],
                }))
                result, state = self.run_shutdown(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                target = args[0] if args[0] != "--purge" else args[1]
                self.assertNotIn(f"gateway-{target}", state["containers"])
                self.assertIn("gateway-praxis", state["containers"])
                self.assertIn("gateway-demo-backend", state["containers"])
                self.assertIn("Shared resources kept", result.stdout)
                expected = [VOLUMES[1]] if target == "litellm" else [VOLUMES[0]]
                self.assertEqual(state["volumes"], expected)

    def test_purge_missing_volumes_is_successful(self):
        self.run_shutdown("--purge")
        result, state = self.run_shutdown("--purge")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(state["volumes"], [])

    def test_volume_removal_failure_is_reported(self):
        result, state = self.run_shutdown("litellm", "--purge", fail_volume=True)
        self.assertEqual(result.returncode, 42)
        self.assertIn("Shutdown failed. Details:", result.stderr)
        self.assertIn("volume removal failed", result.stderr)
        self.assertEqual(state["volumes"], VOLUMES)

    def test_invalid_arguments_do_not_touch_podman(self):
        for args in (("--unknown",), ("litellm", "bifrost", "--purge")):
            with self.subTest(args=args):
                result, state = self.run_shutdown(*args)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(state["calls"], [])

    def test_help_documents_purge_without_touching_podman(self):
        result, state = self.run_shutdown("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--purge", result.stdout)
        self.assertEqual(state["calls"], [])
