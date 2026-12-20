"""Regression checks for isolated MotionLab episode setup and routing."""
import json
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path

from tools.blender_eevee import select_eevee_quality
from tools.engine_router import infer_tier, validate_and_route
from tools.hyperframes_runtime import localize_starter_gsap, provision_core


class ProvisioningTests(unittest.TestCase):
    def test_fresh_episode_imports_local_camera_and_addons(self):
        with tempfile.TemporaryDirectory() as temp:
            episode = Path(temp)
            (episode / "package.json").write_text('{"type":"module"}', encoding="utf-8")
            provision_core(episode)
            core = episode / "core"
            vendor = core / "vendor" / "three" / "examples" / "jsm"
            imports = [
                core / "cameraRig.js",
                core / "storytelling3d.js",
                vendor / "loaders" / "GLTFLoader.js",
                vendor / "objects" / "Reflector.js",
                vendor / "objects" / "Water.js",
                vendor / "objects" / "Water2.js",
                vendor / "postprocessing" / "SSAOPass.js",
                vendor / "postprocessing" / "GTAOPass.js",
            ]
            script = "\n".join(f"await import({json.dumps(path.as_uri())});" for path in imports)
            subprocess.run(["node", "--input-type=module", "-e", script], check=True, cwd=episode)
            self.assertEqual(provision_core(episode), [])

            # Missing modules can be restored without rewriting existing files.
            loader = vendor / "loaders" / "GLTFLoader.js"
            camera = core / "cameraRig.js"
            previous = camera.stat().st_mtime_ns
            loader.unlink()
            self.assertIn(str(loader), provision_core(episode))
            self.assertTrue(loader.is_file())
            self.assertEqual(camera.stat().st_mtime_ns, previous)


    def test_starter_uses_bundled_gsap(self):
        with tempfile.TemporaryDirectory() as temp:
            episode = Path(temp)
            index = episode / "index.html"
            index.write_text('<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>', encoding="utf-8")
            localize_starter_gsap(episode)
            content = index.read_text(encoding="utf-8")
            self.assertIn("./assets/gsap.min.js", content)
            self.assertNotIn("https://", content)
            self.assertTrue((episode / "assets" / "gsap.min.js").is_file())
            localize_starter_gsap(episode)
            self.assertEqual(index.read_text(encoding="utf-8"), content)


class RoutingTests(unittest.TestCase):
    def test_nested_renderer_and_explicit_tier(self):
        self.assertEqual(infer_tier({"visual_refinement": {"renderer": "three"}}), "tier2a")
        self.assertEqual(infer_tier({"visual_refinement": {"renderer": "eevee"}}), "tier2b")
        self.assertEqual(infer_tier({"tier": "tier2b", "engine": "blender"}), "tier2b")
        self.assertEqual(infer_tier({"engine": "html"}), "tier1")

    def test_unlabelled_composition_with_audit_contract(self):
        with tempfile.TemporaryDirectory() as temp:
            episode = Path(temp)
            scenes = episode / "compositions"
            scenes.mkdir()
            (scenes / "baseline.html").write_text('<script type="module" src="./workshop.js"></script>', encoding="utf-8")
            (scenes / "workshop.js").write_text("window.MOTIONLAB_3D_AUDIT = {};", encoding="utf-8")
            plan = {"shots": [
                {"id": "baseline", "start_s": 0, "end_s": 4},
                {"id": "refined", "visual_refinement": {"renderer": "three"}},
                {"id": "2d"},
            ]}
            (episode / "production-plan.json").write_text(json.dumps(plan), encoding="utf-8")
            result = validate_and_route(episode, provision_core=False)
            self.assertTrue(result["passed"])
            self.assertEqual(result["tier_counts"], {"tier1": 1, "tier2a": 2, "tier2b": 0})
            self.assertFalse((episode / "core").exists())


class EEVEEQualityTests(unittest.TestCase):
    def make_scene(self):
        return SimpleNamespace(
            render=SimpleNamespace(engine="BLENDER_EEVEE", use_motion_blur=True, resolution_percentage=100),
            eevee=SimpleNamespace(
                volumetric_samples=32, volumetric_shadow_samples=16, shadow_resolution_scale=0.75,
                volumetric_tile_size="8", taa_render_samples=24, use_volumetric_shadows=True,
            ),
        )

    def test_budget_selects_profile_before_delivery(self):
        scene = self.make_scene()
        calls = []

        def probe(frame):
            calls.append((frame, scene.eevee.volumetric_samples, scene.eevee.taa_render_samples))
            return 0.04 if scene.eevee.volumetric_samples == 16 else 0.4

        result = select_eevee_quality(scene, 100, 10, probe)
        self.assertEqual(result["quality_stage"], 1)
        self.assertEqual([p["stage"] for p in result["quality_probes"]], [0, 1])
        self.assertEqual(calls, [(50, 32, 24), (50, 32, 24), (100, 32, 24), (50, 16, 24), (50, 16, 24), (100, 16, 24)])
        self.assertEqual(scene.eevee.volumetric_samples, 16)
        self.assertTrue(scene.render.use_motion_blur)

    def test_shader_startup_does_not_lower_quality_unnecessarily(self):
        scene = self.make_scene()
        timings = iter([7.8, 0.18, 0.18])
        result = select_eevee_quality(scene, 12, 15, lambda _: next(timings))
        self.assertEqual(result["quality_stage"], 0)
        self.assertEqual(result["quality_probes"][0]["warmup_seconds"], 7.8)
        self.assertAlmostEqual(result["quality_probes"][0]["projected_total_s"], 10.32)

    def test_pin_reuses_settings_without_probes(self):
        scene = self.make_scene()
        result = select_eevee_quality(scene, 150, 15, lambda _: self.fail("Pinned profile ran probes"), quality_stage=4)
        self.assertEqual(result["quality_stage"], 4)
        self.assertEqual(result["quality_probes"], [])
        self.assertEqual(scene.render.resolution_percentage, 75)
        self.assertFalse(scene.render.use_motion_blur)
        self.assertEqual(scene.eevee.taa_render_samples, 12)


class ReviewIsolationTests(unittest.TestCase):
    def test_preflight_and_audit_paths_are_scoped(self):
        from workflows import mcp_server

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            scenes = root / "compositions"
            scenes.mkdir()
            first = scenes / "first.html"
            second = scenes / "second.html"
            first.touch()
            second.touch()

            def fake_script(python, script, args, **kwargs):
                if "--json-out" in args:
                    output = Path(args[args.index("--json-out") + 1])
                else:
                    output = Path(args[args.index("--output") + 1])
                output.write_text(json.dumps({"passed": True}), encoding="utf-8")
                return SimpleNamespace(returncode=0, stdout="", stderr="")

            with patch.object(mcp_server, "REPO_ROOT", root), patch.object(mcp_server, "_run_script", fake_script):
                review_a = mcp_server.visual_preflight(str(first))[0]
                review_b = mcp_server.visual_preflight(str(first))[0]
                audit_a = mcp_server.audit_3d_scene(str(first))
                audit_b = mcp_server.audit_3d_scene(str(second))
                self.assertNotEqual(review_a["report_path"], review_b["report_path"])
                self.assertTrue(Path(review_a["report_path"]).is_file())
                self.assertTrue(Path(review_b["report_path"]).is_file())
                self.assertEqual(Path(audit_a["report_path"]).name, "audit_3d_first.json")
                self.assertEqual(Path(audit_b["report_path"]).name, "audit_3d_second.json")
                self.assertTrue(Path(audit_a["report_path"]).is_file())
                self.assertTrue(Path(audit_b["report_path"]).is_file())


if __name__ == "__main__":
    unittest.main()
