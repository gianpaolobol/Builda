// Copyright 2026 Gian Paolo Franceschini. All rights reserved.
// Run manually with an existing node_modules directory containing Cesium and Playwright.
import assert from 'node:assert/strict';
import {once} from 'node:events';
import fs from 'node:fs/promises';
import http from 'node:http';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

const [dependenciesArgument, artifactArgument] = process.argv.slice(2);
if (!dependenciesArgument || !artifactArgument) {
  throw new Error('Usage: node tests/terrain_glb_browser_smoke.mjs NODE_MODULES TERRAIN_GLB');
}
const dependencies = path.resolve(dependenciesArgument);
const artifact = path.resolve(artifactArgument);
const cesiumRoot = path.join(dependencies, 'cesium/Build/Cesium');
const {chromium} = await import(pathToFileURL(path.join(dependencies, 'playwright/index.mjs')));
const contentTypes = {
  '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.png': 'image/png', '.wasm': 'application/wasm',
};
const server = http.createServer(async (request, response) => {
  try {
    const pathname = new URL(request.url, 'http://localhost').pathname;
    if (pathname === '/') {
      response.setHeader('Content-Type', 'text/html');
      response.end(`<!doctype html><html><head>
        <link rel="stylesheet" href="/cesium/Widgets/widgets.css"></head>
        <body style="margin:0"><div id="view" style="width:900px;height:700px"></div>
        <script>window.CESIUM_BASE_URL='/cesium/'</script>
        <script src="/cesium/Cesium.js"></script></body></html>`);
      return;
    }
    if (pathname === '/terrain.glb') {
      response.setHeader('Content-Type', 'model/gltf-binary');
      response.end(await fs.readFile(artifact));
      return;
    }
    const filename = path.resolve(cesiumRoot, pathname.slice('/cesium/'.length));
    if (!pathname.startsWith('/cesium/') || !filename.startsWith(cesiumRoot + path.sep)) {
      response.writeHead(404);
      response.end();
      return;
    }
    response.setHeader('Content-Type', contentTypes[path.extname(filename)] || 'application/octet-stream');
    response.end(await fs.readFile(filename));
  } catch {
    response.writeHead(404);
    response.end();
  }
});
server.listen(0, '127.0.0.1');
await once(server, 'listening');
const origin = 'http://127.0.0.1:' + server.address().port;
let browser;
try {
  browser = await chromium.launch({
    headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
  });
  const context = await browser.newContext({viewport: {width: 900, height: 700}});
  await context.route('**/*', route => (
    route.request().url().startsWith(origin + '/') ? route.continue() : route.abort()
  ));
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto(origin);
  const result = await page.evaluate(async () => {
    const viewer = new Cesium.Viewer('view', {
      globe: false, baseLayer: false, animation: false, timeline: false,
      geocoder: false, homeButton: false, sceneModePicker: false,
      baseLayerPicker: false, navigationHelpButton: false, fullscreenButton: false,
      infoBox: false, selectionIndicator: false, skyBox: false, skyAtmosphere: false,
      contextOptions: {webgl: {preserveDrawingBuffer: true}},
    });
    viewer.scene.backgroundColor = Cesium.Color.BLACK;
    const model = await Cesium.Model.fromGltfAsync({url: '/terrain.glb'});
    viewer.scene.primitives.add(model);
    const afterFrames = (condition) => new Promise((resolve, reject) => {
      let frames = 0;
      const timeout = setTimeout(() => {remove(); reject(new Error('Render timeout'));}, 15000);
      const remove = viewer.scene.postRender.addEventListener(() => {
        if (condition(++frames)) {
          remove();
          clearTimeout(timeout);
          resolve();
        }
      });
    });
    await afterFrames(() => model.ready);
    // Cesium's local model frame is Z-up after its glTF Y-up conversion.
    const centre = model.boundingSphere.center;
    const destination = Cesium.Cartesian3.add(
      centre, new Cesium.Cartesian3(250, -250, 250), new Cesium.Cartesian3(),
    );
    const direction = Cesium.Cartesian3.normalize(
      Cesium.Cartesian3.subtract(centre, destination, new Cesium.Cartesian3()),
      new Cesium.Cartesian3(),
    );
    viewer.camera.setView({destination, orientation: {direction, up: Cesium.Cartesian3.UNIT_Z}});
    await afterFrames(frames => frames >= 5);
    const canvas = viewer.scene.canvas;
    const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
    const pixels = new Uint8Array(canvas.width * canvas.height * 4);
    gl.readPixels(0, 0, canvas.width, canvas.height, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    let greenPixels = 0;
    for (let i = 0; i < pixels.length; i += 4) {
      const [red, green, blue] = pixels.subarray(i, i + 3);
      if (green > red * 1.08 && green > blue * 1.08 && green > 25) greenPixels++;
    }
    return {cesiumVersion: Cesium.VERSION, ready: model.ready, radius: model.boundingSphere.radius, greenPixels};
  });
  assert.deepEqual(errors, []);
  assert.equal(result.ready, true);
  assert.ok(result.radius > 0);
  assert.ok(result.greenPixels > 1000, 'Terrain must produce visible framebuffer pixels');
  console.log(JSON.stringify(result));
} finally {
  if (browser) await browser.close();
  await new Promise(resolve => server.close(resolve));
}
