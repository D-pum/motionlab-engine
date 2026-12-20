"""Phase B verification tests for the 3 Three.js presets, seek determinism, and 40-style gallery."""
from __future__ import annotations

import functools
import http.server
import json
import shutil
import sys
import threading
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import style_registry  # noqa: E402
from tools.render_3d_presets import _sync_core_files  # noqa: E402
from workflows import mcp_server  # noqa: E402

EX3D_DIR = REPO_ROOT / "docs" / "style-library" / "examples" / "3d"


class Presets3DTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        _sync_core_files()
        cls._harness_page = EX3D_DIR / "_unit_probe.html"
        cls._harness_page.write_text(
            "<!DOCTYPE html><html><body><div id='host'></div><div id='overlay'></div></body></html>\n",
            encoding="utf-8",
        )
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(EX3D_DIR))
        cls._srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls._port = cls._srv.server_address[1]
        threading.Thread(target=cls._srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._srv.shutdown()
        if cls._harness_page.exists():
            cls._harness_page.unlink()

    def _run_browser_eval(self, js_body: str, width: int = 1080, height: int = 1920):
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": width, "height": height})
            errors: list[str] = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{self._port}/_unit_probe.html", wait_until="load")
            result = page.evaluate(js_body)
            browser.close()
        self.assertEqual(errors, [], msg=errors)
        return result

    def test_init_episode_provisions_presets3d_for_3d_style(self) -> None:
        slug = "__test_phase_b_3d_provision__"
        ep_dir = mcp_server.PRODUCTIONS_DIR / slug
        if ep_dir.exists():
            shutil.rmtree(ep_dir)
        try:
            res = mcp_server.init_episode(
                slug=slug,
                title="3D Provision Check",
                style="3d/low-poly-world",
                voiced=False,
                include_sound=False,
            )
            self.assertTrue(res["include_3d"])
            self.assertTrue((ep_dir / "core" / "presets3d" / "lowPolyWorld.js").is_file())
            self.assertTrue((ep_dir / "core" / "presets3d" / "dataCity.js").is_file())
            self.assertTrue((ep_dir / "core" / "presets3d" / "particleMorph.js").is_file())
            self.assertTrue((ep_dir / "core" / "presets3d" / "mount3d.js").is_file())
            self.assertTrue((ep_dir / "core" / "vendor" / "three" / "build" / "three.module.js").is_file())
        finally:
            if ep_dir.exists():
                shutil.rmtree(ep_dir)

    def test_data_city_validation_ten_items_zero_and_long_labels(self) -> None:
        res = self._run_browser_eval(
            """async () => {
              const THREE = await import('./core/vendor/three/build/three.module.js');
              const { createDataCity, validateDataCityItems } = await import('./core/presets3d/dataCity.js');

              const rejected = [];
              for (const bad of [
                [],
                [{ label: 'Neg', value: -3 }],
                [{ label: 'Inf', value: Infinity }],
                [{ label: 'NaN', value: NaN }],
                Array.from({ length: 15 }, (_, i) => ({ label: `K${i}`, value: i + 1 })),
              ]) {
                try { validateDataCityItems(bad); rejected.push(false); }
                catch { rejected.push(true); }
              }

              const host = document.getElementById('host');
              const overlay = document.getElementById('overlay');

              // Zero dataset test
              const zeroCity = createDataCity({
                THREE, container: host, overlayContainer: overlay, width: 1080, height: 1920,
                params: { unit: 'GW', items: [{ label: 'Alpha', value: 0 }, { label: 'Beta', value: 0 }] }
              });
              const isZeroHandled = zeroCity.isAllZero && zeroCity.itemCount === 2;
              zeroCity.dispose();

              // 10-item long label test (prevent silent 7-item truncation!)
              const items10 = Array.from({ length: 10 }, (_, i) => ({
                label: `Long Sector Label #${i + 1} Ultra`,
                value: (i + 1) * 7.5,
              }));
              const city10 = createDataCity({
                THREE, container: host, overlayContainer: overlay, width: 1080, height: 1920,
                params: { unit: 'TWh', items: items10 }
              });
              const allWithinSafe = [];
              for (const t of [0.2, 1.8, 3.5, 5.0]) {
                city10.seek(t);
                const bounds = city10.getLabelBounds();
                const ok = bounds.every(b =>
                  Number.isFinite(b.left) && Number.isFinite(b.top) &&
                  b.left >= 118 && b.right <= 870 && b.top >= 295 && b.bottom <= 1160
                );
                allWithinSafe.push(ok);
              }
              const count = city10.itemCount;
              city10.dispose();
              return { rejected, isZeroHandled, count, allWithinSafe };
            }"""
        )
        self.assertEqual(res["rejected"], [True, True, True, True, True])
        self.assertTrue(res["isZeroHandled"])
        self.assertEqual(res["count"], 10)
        self.assertEqual(res["allWithinSafe"], [True, True, True, True])

    def test_particle_morph_long_text_midpoint_and_stable_hold(self) -> None:
        res = self._run_browser_eval(
            """async () => {
              const THREE = await import('./core/vendor/three/build/three.module.js');
              const { createParticleMorph } = await import('./core/presets3d/particleMorph.js');

              const host = document.getElementById('host');
              const badMsgs = [];
              for (const txt of ['', '   ', 'X'.repeat(55)]) {
                try { createParticleMorph({ THREE, container: host, params: { text: txt } }); badMsgs.push(false); }
                catch { badMsgs.push(true); }
              }

              const phrase = 'PRECISION PHOTONIC RESONANCE';
              const pm1 = createParticleMorph({
                THREE, container: host, width: 1080, height: 1920, duration: 5.0,
                params: { text: phrase, seed: 99, scatterStart: 0.2, resolveAt: 2.2 }
              });
              pm1.seek(1.2);
              const mid1 = pm1.getAuditState(1.2).telemetry.samplePositions;
              pm1.seek(3.0);
              const holdA = pm1.getAuditState(3.0).telemetry.samplePositions;
              pm1.seek(4.8);
              const holdB = pm1.getAuditState(4.8).telemetry.samplePositions;
              const info = { text: pm1.sample.text, lines: pm1.sample.lines, count: pm1.sample.count };
              pm1.dispose();

              const pm2 = createParticleMorph({
                THREE, container: host, width: 1080, height: 1920, duration: 5.0,
                params: { text: phrase, seed: 99, scatterStart: 0.2, resolveAt: 2.2 }
              });
              pm2.seek(1.2);
              const mid2 = pm2.getAuditState(1.2).telemetry.samplePositions;
              pm2.dispose();
              return { badMsgs, info, mid1, mid2, holdA, holdB };
            }"""
        )
        self.assertEqual(res["badMsgs"], [True, True, True])
        self.assertEqual(res["info"]["text"], "PRECISION PHOTONIC RESONANCE")
        self.assertGreaterEqual(len(res["info"]["lines"]), 2)
        self.assertGreater(res["info"]["count"], 200)
        self.assertEqual(res["mid1"], res["mid2"])
        self.assertEqual(res["holdA"], res["holdB"])

    def test_low_poly_world_grounding_and_phase_b_outputs(self) -> None:
        val = style_registry.validate_registry(check_previews=True, check_examples=True)
        self.assertTrue(val["passed"], msg=val)
        self.assertEqual(val["shortlisted_40_count"], 40)

        bench_path = EX3D_DIR / "benchmark_report.json"
        self.assertTrue(bench_path.is_file())
        bench = json.loads(bench_path.read_text(encoding="utf-8"))
        self.assertEqual(len(bench["results"]), 3)
        for item in bench["results"]:
            self.assertTrue(item["audit_passed"])
            p_clip = REPO_ROOT / item["portrait"]["clip"]
            l_clip = REPO_ROOT / item["landscape"]["clip"]
            self.assertTrue(p_clip.is_file())
            self.assertTrue(l_clip.is_file())


if __name__ == "__main__":
    unittest.main()
