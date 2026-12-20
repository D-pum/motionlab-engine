"""Test the actual MotionLab stdio server and optionally scaffold a new portrait project."""
from __future__ import annotations

import argparse
import asyncio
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
    "patch_segment", "export_publish_bundle",
}


def check_voice():
    exe = ROOT / ".venv-chatterbox" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not exe.is_file():
        raise SystemExit(
            f"Chatterbox runtime not found at {exe}. Install Python 3.11 + "
            "tools/chatterbox/requirements.txt into .venv-chatterbox (see README.md)."
        )
    probe = "\n".join(
        [
            "import importlib.metadata as md, huggingface_hub, perth, soundfile, torch",
            "from chatterbox.tts import ChatterboxTTS",
            "from chatterbox.tts_turbo import ChatterboxTurboTTS",
            "from faster_whisper import WhisperModel",
            "if not torch.cuda.is_available():",
            "    raise SystemExit('CUDA is not available in .venv-chatterbox')",
            "perth.PerthImplicitWatermarker()",
            "for fn in ('ve.safetensors','t3_cfg.safetensors','s3gen.safetensors','tokenizer.json','conds.pt'):",
            "    huggingface_hub.hf_hub_download('ResembleAI/chatterbox', fn, local_files_only=True)",
            "for fn in ('config.json','model.bin','tokenizer.json','vocabulary.txt'):",
            "    huggingface_hub.hf_hub_download('Systran/faster-whisper-small.en', fn, local_files_only=True)",
            "turbo_ok = True",
            "try:",
            "    huggingface_hub.snapshot_download('ResembleAI/chatterbox-turbo', allow_patterns=['*.safetensors','*.json','*.txt','*.pt','*.model'], local_files_only=True)",
            "except Exception:",
            "    turbo_ok = False",
            "print(f\"Chatterbox CUDA + Base + Whisper small.en OK (chatterbox-tts {md.version('chatterbox-tts')}, {torch.cuda.get_device_name(0)}, turbo={'cached' if turbo_ok else 'not-cached'})\")",
        ]
    )
    subprocess.run([str(exe), "-B", "-c", probe], check=True)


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
    parser.add_argument("--voice", action="store_true", help="Check Chatterbox CUDA runtime, Base/Whisper models, and Perth compatibility")
    parser.add_argument("--init", metavar="SLUG", help="Create a new local project using MCP init_episode")
    args = parser.parse_args()
    if args.voice:
        check_voice()
    asyncio.run(check(args.init))
