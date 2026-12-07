"""Render and mux the master video with Chromium WebCodecs (or software fallback) and FFmpeg."""
from argparse import ArgumentParser
from base64 import b64decode
from contextlib import nullcontext
from math import isfinite
from os import environ
from pathlib import Path
from subprocess import BELOW_NORMAL_PRIORITY_CLASS, PIPE, Popen
from uuid import uuid4

from playwright.sync_api import sync_playwright

from _browser import launch_browser, observe_contexts, verify_renderer
from _stage_server import serve_workspace

WIDTH, HEIGHT = 1080, 1920

CONFIGURE = """async ([width,height,fps,software]) => {
    OPENER.resize(width,height);
    const config = {
      codec:"avc1.64002a", width, height, framerate:fps, bitrate:13500000,
      hardwareAcceleration: software ? "no-preference" : "prefer-hardware",
      latencyMode:"realtime", avc:{format:"annexb"}
    };
    const hasWebCodecs = typeof VideoEncoder !== "undefined" && typeof VideoFrame !== "undefined";
    if (hasWebCodecs && (await VideoEncoder.isConfigSupported(config)).supported) {
      const chunks=[];
      const native={chunks,error:null};
      native.encoder=new VideoEncoder({
        output(chunk){
          const copy=new Uint8Array(chunk.byteLength);
          chunk.copyTo(copy);
          chunks.push(copy);
        },
        error(error){native.error=String(error);}
      });
      native.encoder.configure(config);
      window.nativeCapture=native;
      return "webcodecs";
    }
    if (!software) {
      throw new Error("Native H.264 encoding is unavailable. Retry with --software if no D3D11/WebCodecs GPU is present.");
    }
    const readCanvas = document.createElement("canvas");
    readCanvas.width = width;
    readCanvas.height = height;
    const ctx = readCanvas.getContext("2d", { willReadFrequently: true });
    window.rgbaCapture = { ctx, width, height };
    return "rgba";
}"""

CAPTURE = """async ([start,first,count,fps]) => {
    const {encoder,chunks}=window.nativeCapture;
    const stage=document.getElementById("stage");
    for(let offset=0;offset<count;offset++){
      const frameIndex=first+offset;
      OPENER.seek(start+frameIndex/fps);
      const frame=new VideoFrame(stage,{timestamp:Math.round(frameIndex*1000000/fps)});
      encoder.encode(frame,{keyFrame:offset===0});
      frame.close();
      while(encoder.encodeQueueSize>10 && !window.nativeCapture.error)
        await new Promise(resolve=>setTimeout(resolve,2));
      if(window.nativeCapture.error)throw new Error(window.nativeCapture.error);
    }
    await encoder.flush();
    if(chunks.length!==count)
      throw new Error("Encoded "+chunks.length+" frames, expected "+count);
    let payload="";
    for(const bytes of chunks)
      for(let i=0;i<bytes.length;i+=16384)
        payload+=String.fromCharCode(...bytes.subarray(i,i+16384));
    chunks.length=0;
    return btoa(payload);
}"""

CAPTURE_RGBA = """([start,first,count,fps]) => {
    const {ctx, width, height} = window.rgbaCapture;
    const stage = document.getElementById("stage");
    const frameBytes = width * height * 4;
    const all = new Uint8Array(frameBytes * count);
    for (let offset = 0; offset < count; offset++) {
      const frameIndex = first + offset;
      OPENER.seek(start + frameIndex / fps);
      ctx.clearRect(0, 0, width, height);
      ctx.drawImage(stage, 0, 0, width, height);
      const data = ctx.getImageData(0, 0, width, height).data;
      all.set(data, offset * frameBytes);
    }
    let payload = "";
    for (let i = 0; i < all.length; i += 16384)
      payload += String.fromCharCode(...all.subarray(i, i + 16384));
    return btoa(payload);
}"""


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path, help="Production index.html with OPENER.ready, resize and seek")
    parser.add_argument("--audio", required=True, type=Path, help="Finished narration, music and effects mix")
    parser.add_argument("--duration", required=True, type=float, help="Full timeline length in seconds")
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--end", type=float)
    parser.add_argument("--fps", type=int, default=60)
    parser.add_argument("--width", type=int, default=WIDTH)
    parser.add_argument("--height", type=int, default=HEIGHT)
    parser.add_argument("--software", action="store_true", help="Use SwiftShader WebGL and libx264 fallback if needed")
    parser.add_argument("--serve", action="store_true", help="Serve workspace over local HTTP instead of file://")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    fps = args.fps
    if min(args.width, args.height) < 2 or args.width % 2 or args.height % 2:
        parser.error("Choose positive even output dimensions.")
    end = args.duration if args.end is None else args.end
    if not all(map(isfinite, (args.duration, args.start, end))) or not 0 <= args.start < end <= args.duration or fps < 1:
        parser.error("Choose a positive frame rate and a range inside the production timeline.")
    if not args.scene.is_file() or not args.audio.is_file():
        parser.error("The scene and final audio mix must exist.")
    frames = round((end - args.start) * fps)
    if frames < 1:
        parser.error("The requested range is shorter than one frame.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pending = args.output.with_name(f"{args.output.stem}.{uuid4().hex}.partial.mp4")

    cached_browser = Path.home() / "AppData/Local/ms-playwright"
    if cached_browser.is_dir():
        environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(cached_browser))

    workspace_root = Path(__file__).resolve().parents[2]
    url_ctx = serve_workspace(workspace_root, args.scene) if args.serve else nullcontext(args.scene.resolve().as_uri())

    with url_ctx as scene_url, sync_playwright() as playwright:
        browser = launch_browser(playwright, args.software)
        page = browser.new_page(viewport={"width": 540, "height": 960})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        observe_contexts(page)
        page.goto(scene_url, wait_until="load")
        verify_renderer(page, args.software)
        if errors:
            raise RuntimeError("\n".join(errors))
        page.wait_for_function("window.OPENER?.ready", timeout=15000, polling=100)
        mode = page.evaluate(CONFIGURE, [args.width, args.height, fps, args.software])

        if mode == "webcodecs":
            command = [
                "ffmpeg", "-y", "-loglevel", "error", "-r", str(fps), "-f", "h264", "-i", "-",
                "-ss", str(args.start), "-i", str(args.audio.resolve()), "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-movflags", "+faststart", "-t", str(frames / fps), str(pending),
            ]
            batch = 2 * fps
            capture_fn = CAPTURE
        else:
            command = [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{args.width}x{args.height}", "-r", str(fps), "-i", "-",
                "-ss", str(args.start), "-i", str(args.audio.resolve()), "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "medium",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-movflags", "+faststart", "-t", str(frames / fps), str(pending),
            ]
            batch = max(1, min(8, fps))
            capture_fn = CAPTURE_RGBA

        with Popen(command, stdin=PIPE, creationflags=BELOW_NORMAL_PRIORITY_CLASS) as encoder:
            try:
                for first in range(0, frames, batch):
                    if first % (8 * fps) == 0:
                        print(f"Viz3D ({mode}): {first}/{frames} frames", flush=True)
                    count = min(batch, frames - first)
                    data = page.evaluate(capture_fn, [args.start, first, count, fps])
                    encoder.stdin.write(b64decode(data))
                    if errors:
                        raise RuntimeError("\n".join(errors))
            finally:
                encoder.stdin.close()
            if encoder.wait() != 0:
                raise RuntimeError("FFmpeg could not mux/encode the captured video stream.")
        browser.close()
    pending.replace(args.output)
    print(args.output, flush=True)


if __name__ == "__main__":
    main()
