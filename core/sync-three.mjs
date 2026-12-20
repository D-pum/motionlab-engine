import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const core = dirname(fileURLToPath(import.meta.url));
const source = resolve(core, '../node_modules/three');
const destination = resolve(core, 'vendor/three');
const files = [
  'LICENSE',
  'build/three.module.js',
  'build/three.core.js',
  'examples/jsm/environments/RoomEnvironment.js',
  'examples/jsm/loaders/GLTFLoader.js',
  'examples/jsm/utils/BufferGeometryUtils.js',
  'examples/jsm/utils/SkeletonUtils.js',
  'examples/jsm/objects/Reflector.js',
  'examples/jsm/objects/Refractor.js',
  'examples/jsm/objects/Water.js',
  'examples/jsm/objects/Water2.js',
  'examples/jsm/postprocessing/SSAOPass.js',
  'examples/jsm/postprocessing/GTAOPass.js',
  'examples/jsm/shaders/SSAOShader.js',
  'examples/jsm/shaders/GTAOShader.js',
  'examples/jsm/shaders/PoissonDenoiseShader.js',
  'examples/jsm/math/SimplexNoise.js',
  'examples/jsm/postprocessing/EffectComposer.js',
  'examples/jsm/postprocessing/RenderPass.js',
  'examples/jsm/postprocessing/BokehPass.js',
  'examples/jsm/postprocessing/UnrealBloomPass.js',
  'examples/jsm/postprocessing/ShaderPass.js',
  'examples/jsm/postprocessing/OutputPass.js',
  'examples/jsm/postprocessing/Pass.js',
  'examples/jsm/postprocessing/MaskPass.js',
  'examples/jsm/shaders/BokehShader.js',
  'examples/jsm/shaders/CopyShader.js',
  'examples/jsm/shaders/LuminosityHighPassShader.js',
  'examples/jsm/shaders/OutputShader.js',
];

// Browser-native relative imports also work within an isolated episode server.
for (const file of files) {
  const target = resolve(destination, file);
  await mkdir(dirname(target), { recursive: true });
  let content = await readFile(resolve(source, file));
  if (file.startsWith('examples/')) {
    const modulePath = relative(dirname(target), resolve(destination, 'build/three.module.js')).split(sep).join('/');
    const code = content.toString('utf8');
    content = Buffer.from(code.replace(/(from\s+)["']three["']/g, `$1'${modulePath}'`));
  }
  const existing = await readFile(target).catch(error => {
    if (error.code === 'ENOENT') return null;
    throw error;
  });
  if (!existing || !existing.equals(content)) await writeFile(target, content);
}
const { version } = JSON.parse(await readFile(resolve(source, 'package.json'), 'utf8'));
console.log(`Synced three@${version} to core/vendor/three`);
