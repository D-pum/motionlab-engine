const software = process.argv.includes('--software');
const windows = process.platform === 'win32';

export function browserFlags(extra = []) {
  const flags = [...extra, '--enable-webgl', '--enable-gpu', '--ignore-gpu-blocklist'];
  if (software) flags.push('--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader');
  else if (windows) flags.push('--use-gl=angle', '--use-angle=d3d11', '--force_high_performance_gpu', '--disable-software-rasterizer');
  if (windows) flags.push('--headless=new');
  return flags;
}

export async function launchBrowser(chromium, options = {}) {
  const args = browserFlags(options.args);
  if (!windows) return chromium.launch({...options, args});
  if (/headless[_-]shell/i.test(options.executablePath || '')) throw new Error('Select full Chromium or Chrome.');
  try { return await chromium.launch({...options, channel: 'chromium', args}); }
  catch (error) {
    if (options.executablePath || !/doesn.t exist/i.test(error.message)) throw error;
    return chromium.launch({...options, channel: 'chrome', args});
  }
}

// Install before navigation so offscreen WebGL canvases used by a 2D stage are visible too.
export async function observeContexts(page, preserve = false) {
  function install(preserve) {
    const original = HTMLCanvasElement.prototype.getContext;
    const contexts = new Set();
    window.__motionlabContexts = contexts;
    HTMLCanvasElement.prototype.getContext = function(type, ...args) {
      if (!['webgl', 'webgl2', 'experimental-webgl'].includes(type))
        return original.call(this, type, ...args);
      if (preserve) args[0] = {...args[0], preserveDrawingBuffer: true};
      const gl = original.call(this, type, ...args);
      if (gl && !Array.from(contexts).some(ref => ref.deref() === gl))
        contexts.add(new WeakRef(gl));
      return gl;
    };
  }
  if (page.addInitScript) await page.addInitScript(install, preserve);
  else await page.evaluateOnNewDocument(install, preserve);
}

export async function verifyRenderer(page) {
  const renderer = await page.evaluate(() => {
    const active = [...window.__motionlabContexts].map(ref => ref.deref()).filter(gl => gl && !gl.isContextLost());
    const canvas = document.createElement('canvas');
    const probe = active.length ? null : canvas.getContext('webgl2') || canvas.getContext('webgl');
    if (probe) active.push(probe);
    if (!active.length) throw new Error('WebGL unavailable. Check the graphics driver or pass --software.');
    try {
      return [...new Set(active.map(gl => {
        const info = gl.getExtension('WEBGL_debug_renderer_info');
        if (!info) throw new Error('Chromium did not expose its WebGL renderer.');
        return gl.getParameter(info.UNMASKED_RENDERER_WEBGL);
      }))].join(' | ');
    } finally { probe?.getExtension('WEBGL_lose_context')?.loseContext(); }
  });
  console.log(`WEBGL_RENDERER=${renderer}`);
  if (!software && /swiftshader|basic render driver/i.test(renderer))
    throw new Error(`Software adapter detected: ${renderer}. Select a GPU or pass --software.`);
}
