"""Test the actual MotionLab stdio server and optionally scaffold a new portrait project."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "init_episode", "generate_voice_and_captions", "resize_media", "build_3d_asset",
    "visual_preflight", "audit_3d_scene", "audit_audio", "hyperframes_check",
    "hyperframes_snapshot", "hyperframes_render", "verify_and_preview",
}


def check_voice():
    base = ROOT / "tools/kokoro"
    exe = base / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    subprocess.run([str(exe), "-c", "import kokoro_onnx, numpy"], check=True)
    files = {
        "kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
        "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
    }
    for name, expected in files.items():
        with (base / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise SystemExit(f"Unexpected SHA-256 for {name}. Check the model release in README.md.")
    print("Kokoro imports and model checksums OK")


async def check(slug: str | None):
    for name in ("node", "ffmpeg", "ffprobe"):
        if not shutil.which(name):
            raise SystemExit(f"Add {name} to PATH.")
    cli = ROOT / "node_modules/hyperframes/bin/hyperframes.mjs"
    if not cli.is_file():
        raise SystemExit("Run npm ci at the repository root.")
    version = subprocess.check_output(["node", str(cli), "--version"], text=True).strip()
    print(f"HyperFrames {version}")
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        print(f"Chromium {browser.version}")
        await browser.close()
    server = StdioServerParameters(
        command=sys.executable, args=[str(ROOT / "workflows/mcp_server.py")],
        cwd=str(ROOT), env=dict(os.environ, PYTHONUTF8="1"),
    )
    async with stdio_client(server) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            init = await client.initialize()
            tools = {tool.name for tool in (await client.list_tools()).tools}
            if EXPECTED - tools:
                raise RuntimeError(f"Missing tools: {sorted(EXPECTED - tools)}")
            print(f"{init.server_info.name} ready with {len(tools)} MCP tools")
            if slug:
                result = await client.call_tool("init_episode", {"slug": slug})
                if result.is_error:
                    raise RuntimeError(str(result.content[0])[:1500])
                folder = ROOT / "productions" / slug
                plan = json.loads((folder / "production-plan.json").read_text(encoding="utf-8"))
                index = (folder / "index.html").read_text(encoding="utf-8")
                for attr in ("width", "height"):
                    if f'data-{attr}="{plan["output"][attr]}"' not in index:
                        raise RuntimeError(f"Project {attr} differs from its production plan.")
                print(f"Created {folder}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--voice", action="store_true", help="Check Kokoro and the two local model hashes")
    parser.add_argument("--init", metavar="SLUG", help="Create a new local project using MCP init_episode")
    args = parser.parse_args()
    if args.voice:
        check_voice()
    asyncio.run(check(args.init))
