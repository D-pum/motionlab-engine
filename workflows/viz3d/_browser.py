"""Shared Chromium launch and adapter verification for MotionLab captures."""
import sys

from playwright.sync_api import Error


def browser_flags(software=False):
    flags = ["--headless=new", "--enable-gpu", "--ignore-gpu-blocklist", "--enable-webgl"]
    if software:
        flags += ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
    else:
        if sys.platform == "win32":
            flags += ["--use-gl=angle", "--use-angle=d3d11", "--force_high_performance_gpu"]
        flags.append("--disable-software-rasterizer")
    return flags


def launch_browser(playwright, software=False, extra_args=()):
    flags = [*extra_args, *browser_flags(software)]
    try:
        return playwright.chromium.launch(channel="chromium", args=flags)
    except Error as error:
        if "doesn't exist" not in str(error) or sys.platform != "win32":
            raise
        return playwright.chromium.launch(channel="chrome", args=flags)


def observe_contexts(page):
    page.add_init_script("""(() => {
        window.__motionlabContexts = new Set();
        const original = HTMLCanvasElement.prototype.getContext;
        HTMLCanvasElement.prototype.getContext = function(type, ...args) {
            const ctx = original.call(this, type, ...args);
            if (ctx && ['webgl', 'webgl2', 'experimental-webgl'].includes(type))
                window.__motionlabContexts.add(ctx);
            return ctx;
        };
    })()""")


def verify_renderer(page, software):
    renderer = page.evaluate("""() => {
        // A stage can composite offscreen WebGL onto a visible 2D canvas.
        const active = [...window.__motionlabContexts].filter(gl => !gl.isContextLost());
        const probe = active.length ? null : document.createElement('canvas').getContext('webgl2');
        if (probe) active.push(probe);
        if (!active.length) throw new Error('WebGL unavailable. Check your driver or pass --software.');
        try {
            return [...new Set(active.map(gl => {
                const info = gl.getExtension('WEBGL_debug_renderer_info');
                if (!info) throw new Error('Chromium did not expose its WebGL renderer.');
                return gl.getParameter(info.UNMASKED_RENDERER_WEBGL);
            }))].join(' | ');
        } finally {
            probe?.getExtension('WEBGL_lose_context')?.loseContext();
        }
    }""")
    print(f"WEBGL_RENDERER={renderer}", flush=True)
    if not software and any(name in renderer.lower() for name in ("swiftshader", "basic render driver")):
        raise RuntimeError(f"Software adapter detected: {renderer}. Select the GPU or pass --software.")

