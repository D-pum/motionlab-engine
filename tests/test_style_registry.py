"""Phase A verification tests for the 106-style registry, discovery, routing, and browser build."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import engine_router, style_registry  # noqa: E402
from workflows import mcp_server  # noqa: E402


class StyleRegistryTests(unittest.TestCase):
    def test_registry_has_106_unique_entries_and_exact_40_manifest(self) -> None:
        entries = style_registry.load_registry()
        self.assertEqual(len(entries), 106)
        shortlisted = [e["id"] for e in entries if e.get("shortlisted_40")]
        self.assertEqual(len(shortlisted), 40)
        self.assertEqual(set(shortlisted), set(style_registry.APPROVED_40_IDS))

        legacy = [e for e in entries if not e.get("shortlisted_40")]
        self.assertEqual(len(legacy), 66)

        report = style_registry.validate_registry(entries=entries)
        self.assertTrue(report["passed"], msg=report)

    def test_case_sensitive_ids_and_legacy_alias_resolution(self) -> None:
        # Exact case works
        e1 = style_registry.resolve_style("anidoodle/charcoalErasure")
        self.assertEqual(e1["id"], "anidoodle/charcoalErasure")
        e2 = style_registry.resolve_style("anidoodle/paperCraft")
        self.assertEqual(e2["id"], "anidoodle/paperCraft")

        # Wrong case on explicit qualified ID fails loudly with close match
        with self.assertRaises(style_registry.UnknownStyleError) as ctx:
            style_registry.resolve_style("anidoodle/charcoalerasure")
        self.assertIn("anidoodle/charcoalErasure", ctx.exception.suggestions)

        # Bare legacy slug continues resolving without breaking older plans
        legacy = style_registry.resolve_style("blueprint")
        self.assertEqual(legacy["id"], "lemo/blueprint")
        self.assertEqual(legacy["source"], "lemo-opuscar")

    def test_path_traversal_guard_rejects_escape(self) -> None:
        with self.assertRaises(ValueError):
            style_registry.resolve_trusted_path("../../etc/passwd")

    def test_topic_ranking_returns_reasons_and_relevant_picks(self) -> None:
        indian_hits = style_registry.rank_styles("indian textile peacock craft", shortlisted_only=True, top=3)
        self.assertGreaterEqual(len(indian_hits), 1)
        self.assertEqual(indian_hits[0]["id"], "mm/kalamkari")
        self.assertTrue(indian_hits[0]["rank_reason"])

        three_hits = style_registry.rank_styles("compare numbers 3d towers", pack="three-preset-3", top=2)
        self.assertEqual(three_hits[0]["id"], "3d/data-city")

    def test_browser_html_is_offline_and_embeds_40_filters(self) -> None:
        html_doc = style_registry.build_browser_html()
        self.assertNotIn("http://", html_doc)
        self.assertNotIn("https://fonts.googleapis.com", html_doc)
        self.assertIn("anidoodle/charcoalErasure", html_doc)
        self.assertIn("Approved 40 Pack", html_doc)
        self.assertIn("Indian Storytelling", html_doc)
        self.assertIn("3D Presets", html_doc)
        self.assertIn("Copy Request", html_doc)

    def test_init_episode_and_engine_router_shot_overrides(self) -> None:
        slug = "__test_phase_a_style_routing__"
        ep_dir = mcp_server.PRODUCTIONS_DIR / slug
        if ep_dir.exists():
            shutil.rmtree(ep_dir)
        try:
            with self.assertRaises(ValueError) as bad_ctx:
                mcp_server.init_episode(slug=slug, style="anidoodle/papercraft")
            self.assertIn("anidoodle/paperCraft", str(bad_ctx.exception))

            out = mcp_server.init_episode(
                slug=slug,
                title="Phase A Route Check",
                brief="Test routing",
                style="mm/kalamkari",
                voiced=False,
                include_sound=False,
            )
            self.assertFalse(out["include_3d"])
            self.assertEqual(out["resolved_style"]["id"], "mm/kalamkari")
            plan = json.loads(Path(out["plan_path"]).read_text(encoding="utf-8"))
            self.assertEqual(plan["format"], "mm/kalamkari")
            self.assertEqual(plan["style_id"], "mm/kalamkari")
            self.assertEqual(plan["style_recipe"], "docs/style-library/recipes/mm/kalamkari.md")

            # Add two shots: shot 1 inherits episode style, shot 2 overrides with 3d/data-city
            plan["shots"] = [
                {"id": "S01", "duration_s": 3.0},
                {"id": "S02", "style_id": "3d/data-city", "duration_s": 3.0},
            ]
            Path(out["plan_path"]).write_text(json.dumps(plan, indent=2), encoding="utf-8")

            routed = engine_router.validate_and_route(ep_dir, provision_core=False)
            self.assertTrue(routed["passed"], msg=routed)
            self.assertEqual(routed["routed_shots"][0]["style_id"], "mm/kalamkari")
            self.assertEqual(routed["routed_shots"][0]["tier"], "tier1")
            self.assertEqual(routed["routed_shots"][1]["style_id"], "3d/data-city")
            self.assertEqual(routed["routed_shots"][1]["tier"], "tier2a")
        finally:
            if ep_dir.exists():
                shutil.rmtree(ep_dir)

    def test_offline_gallery_browser_playwright_and_non_preset_previews(self) -> None:
        from playwright.sync_api import sync_playwright

        # Verify all 37 non-preset preview JPGs exist and are valid non-empty JPEGs
        for sid in style_registry.APPROVED_40_IDS:
            if sid.startswith("3d/"):
                continue
            entry = style_registry.resolve_style(sid)
            preview = REPO_ROOT / entry["preview_path"]
            self.assertTrue(preview.is_file(), msg=f"Missing preview {preview}")
            self.assertGreater(preview.stat().st_size, 5000, msg=f"Tiny preview {preview}")

        gallery_url = (REPO_ROOT / "docs" / "style-library" / "index.html").resolve().as_uri()
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page_errors: list[str] = []
            page.on("pageerror", lambda err: page_errors.append(str(err)))
            page.goto(gallery_url, wait_until="load")
            self.assertEqual(page_errors, [], msg=page_errors)

            # Default Approved 40 Pack view shows 40 cards
            self.assertEqual(page.locator(".card").count(), 40)

            # Click Indian Storytelling filter -> 14 cards
            page.get_by_role("button", name="Indian Storytelling (14)").click()
            self.assertEqual(page.locator(".card").count(), 14)

            # Click Explainer & Documentary filter -> 23 cards
            page.get_by_role("button", name="Explainer & Documentary (23)").click()
            self.assertEqual(page.locator(".card").count(), 23)

            # Click 3D Presets filter -> 3 cards
            page.get_by_role("button", name="3D Presets (3)").click()
            self.assertEqual(page.locator(".card").count(), 3)

            # Search exact case-sensitive ID and open DNA & Recipe modal
            page.get_by_role("button", name="Approved 40 Pack (40)").click()
            page.locator("#search").fill("charcoalErasure")
            self.assertEqual(page.locator(".card").count(), 1)
            page.get_by_role("button", name="DNA & Recipe").first.click()
            self.assertIn("docs/style-library/recipes/anidoodle/charcoalErasure.md", page.locator("#m-body").inner_text())
            browser.close()


if __name__ == "__main__":
    unittest.main()
