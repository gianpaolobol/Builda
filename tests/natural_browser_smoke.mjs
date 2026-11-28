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
  throw new Error('Usage: node tests/natural_browser_smoke.mjs NODE_MODULES NATURAL_GEOJSON');
}
const dependencies = path.resolve(dependenciesArgument);
const artifact = path.resolve(artifactArgument);
const expected = JSON.parse(await fs.readFile(artifact, 'utf8'));
const ringSignature = positions => {
  const points = positions.map(point => point.map(coordinate => Number(coordinate.toFixed(7))));
  if (JSON.stringify(points[0]) === JSON.stringify(points.at(-1))) points.pop();
  // Compare undirected edges, preserving connectivity while allowing a
  // cyclic shift or reversed winding. Tolerance: seven decimal degrees.
  return JSON.stringify(points.map((point, index) =>
    JSON.stringify([point, points[(index + 1) % points.length]].sort((a, b) => a[0] - b[0] || a[1] - b[1])),
  ).sort());
};
const polygonSignature = rings => JSON.stringify({
  exterior: ringSignature(rings[0]),
  holes: rings.slice(1).map(ringSignature).sort(),
});
const expectedPolygons = expected.features.flatMap(feature => {
  const geometry = feature.geometry;
  const polygons = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates;
  return polygons.map(polygonSignature);
}).sort();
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
        <div id="attribution" style="position:fixed;bottom:0;background:white;color:black"></div>
        <script>window.CESIUM_BASE_URL='/cesium/'</script>
        <script src="/cesium/Cesium.js"></script></body></html>`);
      return;
    }
    if (pathname === '/layer.geojson') {
      response.setHeader('Content-Type', 'application/json');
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
    const artifact = await (await fetch('/layer.geojson')).json();
    document.getElementById('attribution').textContent = artifact.attribution + ' · ' + artifact.license;
    const data = await Cesium.GeoJsonDataSource.load(artifact, {fill: Cesium.Color.BLUE, stroke: Cesium.Color.CYAN});
    const time = Cesium.JulianDate.now();
    const polygons = data.entities.values.filter(entity => entity.polygon).map(entity => {
      const hierarchy = entity.polygon.hierarchy.getValue(time);
      const coordinates = positions => positions.map(position => {
        const point = Cesium.Cartographic.fromCartesian(position);
        return [Cesium.Math.toDegrees(point.longitude), Cesium.Math.toDegrees(point.latitude)];
      });
      if ((hierarchy.holes || []).some(hole => (hole.holes || []).length)) {
        throw new Error('Unexpected nested polygon hierarchy');
      }
      const layer = entity.properties.layer.getValue(time);
      entity.polygon.material = new Cesium.ColorMaterialProperty(
        layer === 'woodland' ? Cesium.Color.LIME : Cesium.Color.BLUE,
      );
      return [coordinates(hierarchy.positions), ...(hierarchy.holes || []).map(hole => coordinates(hole.positions))];
    });
    await viewer.dataSources.add(data);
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
    await afterFrames(frames => frames >= 3);
    await viewer.zoomTo(data);
    await afterFrames(frames => frames >= 5);
    const canvas = viewer.scene.canvas;
    const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
    const pixels = new Uint8Array(canvas.width * canvas.height * 4);
    gl.readPixels(0, 0, canvas.width, canvas.height, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    let bluePixels = 0, greenPixels = 0;
    for (let i = 0; i < pixels.length; i += 4) {
      const [red, green, blue] = pixels.subarray(i, i + 3);
      if (blue > red * 1.08 && blue > green * 1.08 && blue > 25) bluePixels++;
      if (green > red * 1.08 && green > blue * 1.08 && green > 25) greenPixels++;
    }
    const probes = (artifact.render_probes || []).map(probe => {
      const position = Cesium.Cartesian3.fromDegrees(...probe.coordinate);
      const screen = Cesium.SceneTransforms.worldToWindowCoordinates(viewer.scene, position);
      if (!screen || screen.x < 0 || screen.y < 0 || screen.x >= canvas.width || screen.y >= canvas.height) {
        throw new Error('Render probe outside canvas');
      }
      const offset = ((canvas.height - 1 - Math.floor(screen.y)) * canvas.width + Math.floor(screen.x)) * 4;
      return {expected: probe.layer, rgb: [...pixels.slice(offset, offset + 3)]};
    });
    return {cesiumVersion: Cesium.VERSION, entities: data.entities.values.length, bluePixels, greenPixels, polygons, probes};
  });
  assert.equal(await page.locator('#attribution').textContent(), expected.attribution + ' · ' + expected.license);
  assert.deepEqual(errors, []);
  assert.equal(result.entities, expectedPolygons.length);
  assert.deepEqual(result.polygons.map(polygonSignature).sort(), expectedPolygons, 'Cesium must preserve exterior and hole coordinates');
  const hasWoodland = expected.features.some(feature => feature.properties.layer === 'woodland');
  const hasWater = expected.features.some(feature => feature.properties.layer === 'water');
  assert.ok(!hasWater || result.bluePixels > 1000, 'Water must produce visible framebuffer pixels');
  assert.ok(!hasWoodland || result.greenPixels > 1000, 'Woodland must produce visible framebuffer pixels');
  for (const probe of result.probes) {
    const [red, green, blue] = probe.rgb;
    if (probe.expected === 'background') assert.ok(red < 10 && green < 10 && blue < 10, 'Hole must remain unfilled');
    else if (probe.expected === 'woodland') assert.ok(green > 25 && green > red * 1.08 && green > blue * 1.08, 'Woodland probe must be green');
    else if (probe.expected === 'water') assert.ok(blue > 25 && blue > red * 1.08 && blue > green * 1.08, 'Water probe must be blue');
    else throw new Error('Unsupported synthetic render probe');
  }
  const {polygons, ...metrics} = result;
  console.log(JSON.stringify({...metrics, polygons: polygons.length, holes: polygons.reduce((sum, rings) => sum + rings.length - 1, 0), coordinates_verified: true}));
} finally {
  if (browser) await browser.close();
  await new Promise(resolve => server.close(resolve));
}
