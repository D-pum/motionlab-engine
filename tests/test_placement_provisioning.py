"""Provisioning test for core/poissonPlacement.js in an isolated episode."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.hyperframes_runtime import CORE_MODULES, provision_core


class PoissonProvisioningTests(unittest.TestCase):
    def test_provisioned_poisson_module_imports_and_runs(self):
        self.assertIn("poissonPlacement.js", CORE_MODULES)
        with tempfile.TemporaryDirectory() as temp:
            episode = Path(temp)
            (episode / "package.json").write_text('{"type":"module"}', encoding="utf-8")
            provision_core(episode)
            mod_path = episode / "core" / "poissonPlacement.js"
            self.assertTrue(mod_path.is_file())

            script = (
                "import assert from 'node:assert/strict';\n"
                "import { samplePoissonXZ } from './core/poissonPlacement.js';\n"
                "const a = samplePoissonXZ({ bounds: { minX: 0, maxX: 10, minZ: 0, maxZ: 10 }, minDistance: 1.5, seed: 11, maxCount: 25 });\n"
                "const b = samplePoissonXZ({ bounds: { minX: 0, maxX: 10, minZ: 0, maxZ: 10 }, minDistance: 1.5, seed: 11, maxCount: 25 });\n"
                "assert.ok(a.length >= 10);\n"
                "assert.deepEqual(a, b);\n"
                "console.log(JSON.stringify({ count: a.length, first: a[0] }));\n"
            )
            proc = subprocess.run(
                ["node", "--input-type=module", "-e", script],
                cwd=episode,
                check=True,
                capture_output=True,
                text=True,
            )
            data = json.loads(proc.stdout.strip())
            self.assertGreaterEqual(data["count"], 10)
            self.assertIn("x", data["first"])
            self.assertIn("y", data["first"])
            self.assertIn("z", data["first"])


if __name__ == "__main__":
    unittest.main()
