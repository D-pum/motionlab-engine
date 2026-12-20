/**
 * Deterministic offline WebGL2 GLSL Film & Style Post-Pass.
 * Zero Math.random(), zero runtime CDN calls, clean .dispose() VRAM teardown.
 *
 * Supports two modes seamlessly:
 *  - Source mode (`source` canvas/image provided): full pixel-sampled chromatic aberration,
 *    warm highlight halation, 12 Hz luminance-weighted grain, vignette, scanline, halftone, blueprint tint.
 *  - Transparent DOM overlay mode (`source` omitted): deterministic alpha-composited film grain,
 *    micro vignette, warm corner halation, prism chroma edge split, and style overlays over DOM scenes.
 */

export const GLSL_FINISH_SHADER = Object.freeze({
  vertex: `#version 300 es
precision highp float;
in vec2 aPos;
out vec2 vUv;
void main() {
  vUv = aPos * 0.5 + 0.5;
  gl_Position = vec4(aPos, 0.0, 1.0);
}`,
  fragment: `#version 300 es
precision highp float;

uniform sampler2D uSourceTex;
uniform float uHasSource;
uniform float uTime;
uniform float uFrame;
uniform vec2 uResolution;

uniform float uGrain;
uniform float uHalation;
uniform float uVignette;
uniform float uChroma;
uniform float uScanline;
uniform float uHalftone;
uniform float uBlueprintTint;
uniform vec2 uMotionBlur;

in vec2 vUv;
out vec4 fragColor;

float hash12(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}

float luma(vec3 c) {
  return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

void main() {
  vec2 uv = vUv;
  vec2 px = uv * uResolution;
  float steppedFrame = floor(uFrame * (12.0 / 30.0));
  vec2 seedVec = vec2(steppedFrame * 137.0, steppedFrame * 293.0);

  // Micro-vignette factor
  vec2 vigUv = (uv - 0.5) * vec2(1.06, 1.04);
  float vigDist = dot(vigUv, vigUv);
  float vig = smoothstep(0.88, 0.14, vigDist * (0.95 + uVignette * 0.75));

  // Deterministic 12 Hz film grain
  float g0 = hash12(floor(px) + seedVec) - 0.5;
  float g1 = hash12(floor(px * 0.5) + seedVec * 1.37) - 0.5;
  float grainRaw = mix(g0, g1, 0.35);

  if (uHasSource > 0.5) {
    // 1. Lightweight 5-tap directional shutter blur + chromatic aberration spike
    vec2 mb = uMotionBlur;
    float mbLen = length(mb);
    vec3 col = vec3(0.0);
    if (mbLen > 0.0001) {
      vec2 taps[5];
      taps[0] = -mb;
      taps[1] = -0.5 * mb;
      taps[2] = vec2(0.0);
      taps[3] = 0.5 * mb;
      taps[4] = mb;
      for (int i = 0; i < 5; i++) {
        vec2 suv = clamp(uv + taps[i], 0.0, 1.0);
        if (uChroma > 0.0001) {
          vec2 dir = (suv - 0.5) * uChroma + vec2(uChroma * 0.65, 0.0);
          col.r += texture(uSourceTex, clamp(suv + dir, 0.0, 1.0)).r;
          col.g += texture(uSourceTex, suv).g;
          col.b += texture(uSourceTex, clamp(suv - dir, 0.0, 1.0)).b;
        } else {
          col += texture(uSourceTex, suv).rgb;
        }
      }
      col *= 0.2;
    } else {
      vec2 dir = (uv - 0.5);
      vec2 shift = dir * uChroma + vec2(uChroma * 0.65, 0.0);
      float r = texture(uSourceTex, clamp(uv + shift, 0.0, 1.0)).r;
      float g = texture(uSourceTex, uv).g;
      float b = texture(uSourceTex, clamp(uv - shift, 0.0, 1.0)).b;
      col = vec3(r, g, b);
    }

    // 2. Warm highlight halation (thresholded 5-tap halo)
    vec2 texel = 4.0 / uResolution;
    vec3 glow = vec3(0.0);
    glow += max(vec3(0.0), texture(uSourceTex, uv + vec2(texel.x, 0.0)).rgb - 0.72);
    glow += max(vec3(0.0), texture(uSourceTex, uv - vec2(texel.x, 0.0)).rgb - 0.72);
    glow += max(vec3(0.0), texture(uSourceTex, uv + vec2(0.0, texel.y)).rgb - 0.72);
    glow += max(vec3(0.0), texture(uSourceTex, uv - vec2(0.0, texel.y)).rgb - 0.72);
    col += glow * 0.25 * uHalation * vec3(1.0, 0.56, 0.28);

    // 3. Switchable styles: Scanline, Halftone, Blueprint Tint
    if (uScanline > 0.001) {
      float line = 0.5 + 0.5 * sin(px.y * 1.570796);
      float grille = 0.5 + 0.5 * sin(px.x * 2.094395);
      col *= mix(1.0, 0.78 + 0.22 * line * (0.85 + 0.15 * grille), clamp(uScanline, 0.0, 1.0));
    }
    if (uHalftone > 0.001) {
      mat2 rot = mat2(0.7071, -0.7071, 0.7071, 0.7071);
      vec2 grid = fract((rot * px) / 7.5) - 0.5;
      float dotMask = smoothstep(0.46, 0.18, length(grid));
      float L = luma(col);
      vec3 printed = col * mix(0.72, 1.12, step(length(grid), 0.22 + 0.26 * L) * dotMask);
      col = mix(col, printed, clamp(uHalftone, 0.0, 1.0));
    }
    if (uBlueprintTint > 0.001) {
      float L = luma(col);
      vec3 bp = mix(vec3(0.043, 0.068, 0.095), vec3(0.38, 0.74, 0.86), L);
      col = mix(col, bp, clamp(uBlueprintTint, 0.0, 1.0) * 0.65);
    }

    // 4. Luminance-weighted 12 Hz film grain + micro-vignette
    float lum = luma(col);
    float grainWeight = (1.0 - 0.45 * abs(lum - 0.42)) * uGrain;
    col *= mix(1.0 - uVignette * 0.72, 1.0, vig);
    col = clamp(col + grainRaw * grainWeight, 0.0, 1.0);
    fragColor = vec4(col, 1.0);
  } else {
    // Transparent DOM Overlay Mode: composites cleanly via standard alpha over 2D/3D DOM
    vec3 overlayRgb = vec3(0.0);
    float overlayAlpha = 0.0;

    // Micro-vignette edge darkening
    float vigDark = (1.0 - vig) * uVignette * 0.78;
    overlayAlpha = max(overlayAlpha, vigDark);

    // Subtle warm top-left halation bloom
    float haloDist = length((uv - vec2(0.28, 0.24)) * vec2(1.0, 1.5));
    float warmGlow = exp(-haloDist * 3.4) * uHalation * 0.16;
    overlayRgb += vec3(0.95, 0.62, 0.34) * warmGlow;
    overlayAlpha = max(overlayAlpha, warmGlow);

    // Chromatic aberration edge fringe spike during slams/whip cuts
    if (uChroma > 0.0002) {
      float edge = smoothstep(0.18, 0.92, length(uv - 0.5) * 1.45);
      float fringe = clamp(uChroma * 28.0 * edge, 0.0, 0.48);
      vec3 prism = mix(vec3(0.85, 0.22, 0.16), vec3(0.17, 0.48, 0.85), step(0.5, fract(uv.x * 2.0 + uv.y)));
      overlayRgb += prism * fringe;
      overlayAlpha = max(overlayAlpha, fringe * 0.65);
    }

    // Switchable style overlays
    if (uScanline > 0.001) {
      float sl = 0.5 - 0.5 * sin(px.y * 1.570796);
      float slAlpha = sl * 0.22 * clamp(uScanline, 0.0, 1.0);
      overlayRgb = mix(overlayRgb, vec3(0.03, 0.07, 0.08), slAlpha);
      overlayAlpha = max(overlayAlpha, slAlpha);
    }
    if (uHalftone > 0.001) {
      mat2 rot = mat2(0.7071, -0.7071, 0.7071, 0.7071);
      vec2 grid = fract((rot * px) / 8.0) - 0.5;
      float dots = smoothstep(0.28, 0.12, length(grid)) * 0.14 * clamp(uHalftone, 0.0, 1.0);
      overlayRgb += vec3(0.95, 0.91, 0.83) * dots;
      overlayAlpha = max(overlayAlpha, dots);
    }
    if (uBlueprintTint > 0.001) {
      float bpAlpha = 0.14 * clamp(uBlueprintTint, 0.0, 1.0);
      overlayRgb = mix(overlayRgb, vec3(0.17, 0.36, 0.42), 0.7);
      overlayAlpha = max(overlayAlpha, bpAlpha);
    }

    // Directional motion blur streaks in overlay mode
    float mbLen = length(uMotionBlur);
    if (mbLen > 0.0002) {
      vec2 mDir = uMotionBlur / mbLen;
      float streak = sin(dot(px, vec2(-mDir.y, mDir.x)) * 0.18) * 0.5 + 0.5;
      float mAlpha = clamp(mbLen * 12.0, 0.0, 0.24) * streak;
      overlayRgb += vec3(0.85, 0.80, 0.72) * mAlpha;
      overlayAlpha = max(overlayAlpha, mAlpha * 0.65);
    }

    // 12 Hz deterministic grain pulse
    float gAmt = grainRaw * uGrain * 1.25;
    overlayRgb += vec3(0.5 + gAmt * 4.0) * abs(gAmt);
    overlayAlpha = clamp(overlayAlpha + abs(gAmt) * 0.95, 0.0, 0.85);

    fragColor = vec4(clamp(overlayRgb, 0.0, 1.0), overlayAlpha);
  }
}`,
});

function compileShader(gl, type, source) {
  const shader = gl.createShader(type);
  if (!shader) return null;
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    const info = gl.getShaderInfoLog(shader) || "";
    const lost = gl.isContextLost();
    gl.deleteShader(shader);
    if (!lost && info.trim().length > 0) {
      throw new Error(`GLSL compile error: ${info}`);
    }
    return null;
  }
  return shader;
}

/**
 * Create a standalone WebGL2 GLSL post-pass canvas compositor.
 * Mutate `finish.uniforms.uChroma.value` or pass overrides into `.render({...})`.
 */
export function createGlslFinish({
  width = 1080,
  height = 1920,
  canvas = null,
  fps = 30,
  grain = 0.048,
  halation = 0.22,
  vignette = 0.36,
  chroma = 0.0,
  scanline = 0.0,
  halftone = 0.0,
  blueprintTint = 0.0,
  motionBlur = [0, 0],
} = {}) {
  const targetCanvas = canvas || document.createElement("canvas");
  targetCanvas.width = width;
  targetCanvas.height = height;

  const gl = targetCanvas.getContext("webgl2", {
    alpha: true,
    antialias: false,
    depth: false,
    stencil: false,
    premultipliedAlpha: false,
    preserveDrawingBuffer: true,
    powerPreference: "high-performance",
  });
  if (!gl) {
    throw new Error("WebGL2 unavailable for core/glslFinish.js");
  }

  const noopFinish = {
    canvas: targetCanvas,
    gl,
    uniforms: {
      uGrain: { value: grain },
      uHalation: { value: halation },
      uVignette: { value: vignette },
      uChroma: { value: chroma },
      uScanline: { value: scanline },
      uHalftone: { value: halftone },
      uBlueprintTint: { value: blueprintTint },
      uMotionBlur: { value: [0, 0] },
    },
    setUniforms() {},
    resize() {},
    render() {},
    dispose() {},
  };

  const vs = compileShader(gl, gl.VERTEX_SHADER, GLSL_FINISH_SHADER.vertex);
  const fs = compileShader(gl, gl.FRAGMENT_SHADER, GLSL_FINISH_SHADER.fragment);
  if (!vs || !fs) {
    if (vs) gl.deleteShader(vs);
    if (fs) gl.deleteShader(fs);
    return noopFinish;
  }
  const program = gl.createProgram();
  gl.attachShader(program, vs);
  gl.attachShader(program, fs);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    const info = gl.getProgramInfoLog(program) || "";
    const lost = gl.isContextLost();
    gl.deleteProgram(program);
    gl.deleteShader(vs);
    gl.deleteShader(fs);
    if (!lost && info.trim().length > 0) {
      throw new Error(`GLSL link error: ${info}`);
    }
    return noopFinish;
  }

  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);
  const vbo = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
  gl.bufferData(
    gl.ARRAY_BUFFER,
    new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]),
    gl.STATIC_DRAW
  );
  const aPos = gl.getAttribLocation(program, "aPos");
  gl.enableVertexAttribArray(aPos);
  gl.vertexAttribPointer(aPos, 2, gl.FLOAT, false, 0, 0);

  const sourceTex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, sourceTex);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  // Seed 1x1 dummy pixel so sampler is always complete
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 255]));

  const loc = {};
  for (const name of [
    "uSourceTex", "uHasSource", "uTime", "uFrame", "uResolution",
    "uGrain", "uHalation", "uVignette", "uChroma", "uScanline", "uHalftone", "uBlueprintTint", "uMotionBlur",
  ]) {
    loc[name] = gl.getUniformLocation(program, name);
  }

  const uniforms = {
    uGrain: { value: grain },
    uHalation: { value: halation },
    uVignette: { value: vignette },
    uChroma: { value: chroma },
    uScanline: { value: scanline },
    uHalftone: { value: halftone },
    uBlueprintTint: { value: blueprintTint },
    uMotionBlur: { value: Array.isArray(motionBlur) ? [...motionBlur] : [motionBlur.x || 0, motionBlur.y || 0] },
  };

  let disposed = false;

  function setUniforms(opts = {}) {
    if (opts.grain !== undefined) uniforms.uGrain.value = opts.grain;
    if (opts.halation !== undefined) uniforms.uHalation.value = opts.halation;
    if (opts.vignette !== undefined) uniforms.uVignette.value = opts.vignette;
    if (opts.chroma !== undefined) uniforms.uChroma.value = opts.chroma;
    if (opts.scanline !== undefined) uniforms.uScanline.value = opts.scanline;
    if (opts.halftone !== undefined) uniforms.uHalftone.value = opts.halftone;
    if (opts.blueprintTint !== undefined) uniforms.uBlueprintTint.value = opts.blueprintTint;
    if (opts.motionBlur !== undefined) {
      uniforms.uMotionBlur.value = Array.isArray(opts.motionBlur)
        ? [...opts.motionBlur]
        : [opts.motionBlur.x || 0, opts.motionBlur.y || 0];
    }
  }

  function resize(w, h) {
    if (disposed) return;
    targetCanvas.width = w;
    targetCanvas.height = h;
    gl.viewport(0, 0, w, h);
  }

  function render({
    time = 0,
    frame = null,
    source = null,
    ...overrides
  } = {}) {
    if (disposed) return;
    setUniforms(overrides);

    const fIdx = frame !== null ? frame : Math.floor(Math.max(0, time) * fps);
    gl.viewport(0, 0, targetCanvas.width, targetCanvas.height);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);

    gl.useProgram(program);
    gl.bindVertexArray(vao);

    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, sourceTex);
    if (source) {
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, source);
      gl.uniform1f(loc.uHasSource, 1.0);
    } else {
      gl.uniform1f(loc.uHasSource, 0.0);
    }

    gl.uniform1i(loc.uSourceTex, 0);
    gl.uniform1f(loc.uTime, time);
    gl.uniform1f(loc.uFrame, fIdx);
    gl.uniform2f(loc.uResolution, targetCanvas.width, targetCanvas.height);
    gl.uniform1f(loc.uGrain, uniforms.uGrain.value);
    gl.uniform1f(loc.uHalation, uniforms.uHalation.value);
    gl.uniform1f(loc.uVignette, uniforms.uVignette.value);
    gl.uniform1f(loc.uChroma, uniforms.uChroma.value);
    gl.uniform1f(loc.uScanline, uniforms.uScanline.value);
    gl.uniform1f(loc.uHalftone, uniforms.uHalftone.value);
    gl.uniform1f(loc.uBlueprintTint, uniforms.uBlueprintTint.value);
    const mb = uniforms.uMotionBlur.value;
    gl.uniform2f(loc.uMotionBlur, Array.isArray(mb) ? mb[0] : (mb.x || 0), Array.isArray(mb) ? mb[1] : (mb.y || 0));

    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }

  function dispose() {
    if (disposed) return;
    disposed = true;
    gl.deleteTexture(sourceTex);
    gl.deleteBuffer(vbo);
    gl.deleteVertexArray(vao);
    gl.deleteProgram(program);
    gl.deleteShader(vs);
    gl.deleteShader(fs);
    const lose = gl.getExtension("WEBGL_lose_context");
    if (lose) lose.loseContext();
  }

  return {
    canvas: targetCanvas,
    gl,
    uniforms,
    setUniforms,
    resize,
    render,
    dispose,
  };
}
