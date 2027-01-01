import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

const SIM = 48;
const TOWER_SCALE = 0.5;
const HERO_SCALE = 0.56;
const ENEMY_SCALE = 0.48;
const BOSS_SCALE = 0.62;

const MODEL_FILES = {
  repeater: "tower_repeater",
  arcane: "tower_arcane",
  plasma: "tower_plasma",
  frost: "tower_frost",
  beacon: "tower_beacon",
  guanyu: "hero_guanyu",
  jaina: "hero_jaina",
  zhuge: "hero_zhuge",
  yellow: "enemy_yellow",
  orc: "enemy_orc",
  mite: "enemy_mite",
  iron: "enemy_iron",
  mage: "enemy_mage",
  beast: "enemy_beast",
  dong: "enemy_dong",
  portal: "portal",
  fortress: "fortress",
  tree: "tree",
  treeOak: "tree_oak",
  treeDead: "tree_dead",
  bush: "bush",
  rock: "rock",
  lantern: "lantern",
  grass: "grass",
  flower: "flower",
  pebble: "pebble",
  path: "path_tile",
};

function simToWorld(x, y) {
  return { x: x / SIM, z: y / SIM };
}

function hash(n) {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
}

function canvasTexture(draw, size, repeatX, repeatY) {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = size;
  draw(canvas.getContext("2d"), size);
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  tex.needsUpdate = true;
  return tex;
}

function makeGrassTexture() {
  return canvasTexture((ctx, size) => {
    ctx.fillStyle = "#2a5424";
    ctx.fillRect(0, 0, size, size);
    for (let i = 0; i < 110; i++) {
      const x = hash(i * 8.4) * size;
      const y = hash(i * 9.1 + 3) * size;
      const tone = i % 4;
      ctx.fillStyle = tone === 0 ? "rgba(28, 62, 22, 0.62)" : tone === 1 ? "rgba(118, 142, 52, 0.5)" : tone === 2 ? "rgba(70, 96, 32, 0.46)" : "rgba(46, 78, 28, 0.5)";
      ctx.beginPath();
      ctx.ellipse(x, y, 48 + hash(i) * 120, 28 + hash(i * 2) * 70, hash(i * 3) * 3, 0, Math.PI * 2);
      ctx.fill();
    }
    for (let i = 0; i < 72000; i++) {
      const x = hash(i * 1.7) * size;
      const y = hash(i * 2.9 + 4) * size;
      const g = 62 + hash(i * 3.3) * 92;
      ctx.fillStyle = `rgba(${24 + hash(i) * 30}, ${g}, ${20 + hash(i * 4.1) * 26}, 0.58)`;
      ctx.fillRect(x, y, 1.4, 2.2 + hash(i * 5.2) * 6);
    }
    for (let i = 0; i < 90; i++) {
      const x = hash(i * 11.2) * size;
      const y = hash(i * 13.7 + 2) * size;
      const r = 14 + hash(i * 17.1) * 54;
      const grd = ctx.createRadialGradient(x, y, 2, x, y, r);
      grd.addColorStop(0, "rgba(128, 90, 38, 0.72)");
      grd.addColorStop(1, "rgba(128, 90, 38, 0)");
      ctx.fillStyle = grd;
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fill();
    }
    for (let i = 0; i < 160; i++) {
      const x = hash(i * 19.4) * size;
      const y = hash(i * 23.8 + 6) * size;
      ctx.fillStyle = `rgba(34, 64, 28, ${0.22 + hash(i) * 0.28})`;
      ctx.beginPath();
      ctx.ellipse(x, y, 8 + hash(i * 3) * 22, 5 + hash(i * 5) * 12, hash(i) * 3, 0, Math.PI * 2);
      ctx.fill();
    }
    for (let i = 0; i < 1100; i++) {
      const x = hash(i * 29.1) * size;
      const y = hash(i * 31.7 + 4) * size;
      ctx.strokeStyle = `rgba(${64 + hash(i) * 50}, ${108 + hash(i * 2) * 60}, ${36 + hash(i * 3) * 24}, 0.62)`;
      ctx.lineWidth = 1 + hash(i * 6) * 0.8;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.quadraticCurveTo(x + (hash(i * 4) - 0.5) * 5, y - 3, x + (hash(i * 7) - 0.5) * 8, y - 6 - hash(i * 5) * 8);
      ctx.stroke();
    }
    for (let i = 0; i < 420; i++) {
      const x = hash(i * 41.2) * size;
      const y = hash(i * 43.8 + 2) * size;
      ctx.fillStyle = hash(i) > 0.66 ? "rgba(230, 78, 104, 0.92)" : hash(i) > 0.33 ? "rgba(242, 206, 64, 0.92)" : "rgba(246, 246, 228, 0.88)";
      ctx.beginPath();
      ctx.arc(x, y, 2.1 + hash(i * 2) * 1.8, 0, Math.PI * 2);
      ctx.fill();
    }
    for (let i = 0; i < 180; i++) {
      const x = hash(i * 53.3) * size;
      const y = hash(i * 57.1 + 5) * size;
      ctx.fillStyle = "rgba(90, 86, 74, 0.45)";
      ctx.beginPath();
      ctx.ellipse(x, y, 2 + hash(i) * 3, 1.4 + hash(i * 2) * 2, hash(i * 3), 0, Math.PI * 2);
      ctx.fill();
    }
  }, 1536, 8, 6);
}

function makeDirtTexture() {
  return canvasTexture((ctx, size) => {
    ctx.fillStyle = "#5e492c";
    ctx.fillRect(0, 0, size, size);
    for (let i = 0; i < 28000; i++) {
      const x = hash(i * 2.1) * size;
      const y = hash(i * 3.4 + 1) * size;
      const v = 62 + hash(i * 4.4) * 62;
      ctx.fillStyle = `rgba(${v}, ${v * 0.72}, ${v * 0.42}, 0.5)`;
      ctx.fillRect(x, y, 2, 2);
    }
    for (let i = 0; i < 80; i++) {
      const x = hash(i * 9.2) * size;
      const y = hash(i * 11.4 + 2) * size;
      ctx.strokeStyle = "rgba(48, 36, 20, 0.35)";
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x + 8 + hash(i) * 18, y + (hash(i * 2) - 0.5) * 10);
      ctx.stroke();
    }
    for (let i = 0; i < 60; i++) {
      const x = hash(i * 15.1) * size;
      const y = hash(i * 17.6 + 4) * size;
      ctx.fillStyle = "rgba(70, 92, 42, 0.28)";
      ctx.beginPath();
      ctx.ellipse(x, y, 6 + hash(i) * 10, 3 + hash(i * 3) * 5, hash(i), 0, Math.PI * 2);
      ctx.fill();
    }
  }, 768, 8, 8);
}

function makeStoneTexture() {
  return canvasTexture((ctx, size) => {
    ctx.fillStyle = "#4a463c";
    ctx.fillRect(0, 0, size, size);
    for (let i = 0; i < 360; i++) {
      const x = hash(i * 7.1) * size;
      const y = hash(i * 9.3 + 3) * size;
      const w = 14 + hash(i * 2.2) * 32;
      const h = 10 + hash(i * 3.6) * 20;
      const v = 64 + hash(i * 5.5) * 48;
      ctx.fillStyle = `rgb(${v}, ${v - 4}, ${v - 12})`;
      ctx.fillRect(x, y, w, h);
      ctx.strokeStyle = "rgba(30, 28, 24, 0.5)";
      ctx.strokeRect(x, y, w, h);
      ctx.fillStyle = "rgba(255, 255, 255, 0.06)";
      ctx.fillRect(x + 2, y + 2, w * 0.4, 2);
    }
  }, 768, 5, 4);
}

function makeSky() {
  const mat = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: {
      top: { value: new THREE.Color(0x5d97c8) },
      horizon: { value: new THREE.Color(0xe2c89a) },
      bottom: { value: new THREE.Color(0x7d8f62) },
    },
    vertexShader: "varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
    fragmentShader: `
      varying vec3 vP;
      uniform vec3 top;
      uniform vec3 horizon;
      uniform vec3 bottom;
      void main() {
        float h = normalize(vP).y;
        vec3 col = mix(horizon, top, smoothstep(0.02, 0.62, h));
        col = mix(bottom, col, smoothstep(-0.28, 0.04, h));
        gl_FragColor = vec4(col, 1.0);
      }
    `,
  });
  const sky = new THREE.Mesh(new THREE.SphereGeometry(78, 28, 16), mat);
  sky.frustumCulled = false;
  return sky;
}

function applyPaintContrast(material) {
  if (!material || material.userData.contrasted) return material;
  material.userData.contrasted = true;
  material.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace(
      "#include <map_fragment>",
      `#include <map_fragment>
      {
        float luma = dot(diffuseColor.rgb, vec3(0.299, 0.587, 0.114));
        diffuseColor.rgb = mix(vec3(luma), diffuseColor.rgb, 1.48);
        diffuseColor.rgb = clamp((diffuseColor.rgb - 0.46) * 1.28 + 0.5, 0.0, 1.0);
      }`
    );
  };
  material.customProgramCacheKey = () => "paint-contrast-v2";
  material.needsUpdate = true;
  return material;
}

function prepare(root) {
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    obj.castShadow = true;
    obj.receiveShadow = true;
    const cloneMat = (m) => {
      const c = m.clone();
      if (c.emissive) {
        c.userData.baseEmissive = c.emissive.clone();
        c.userData.baseIntensity = c.emissiveIntensity || 0;
        if (c.emissiveIntensity) c.emissiveIntensity = Math.min(3.6, c.emissiveIntensity * 1.28);
        c.userData.baseIntensity = c.emissiveIntensity || 0;
      }
      if (c.roughness != null) c.roughness = Math.max(0.2, c.roughness * 0.86);
      applyPaintContrast(c);
      return c;
    };
    if (Array.isArray(obj.material)) obj.material = obj.material.map(cloneMat);
    else if (obj.material) obj.material = cloneMat(obj.material);
  });
  return root;
}

function cloneModel(proto, shadows = true) {
  const root = prepare(proto.clone(true));
  if (!shadows) {
    root.traverse((obj) => {
      if (!obj.isMesh) return;
      obj.castShadow = false;
      obj.receiveShadow = false;
    });
  }
  return root;
}

export async function createView(canvas, config, pathTiles) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xc9b48a);
  scene.fog = new THREE.Fog(0xc9b48a, 34, 72);
  scene.add(makeSky());

  const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 160);
  const camTarget = new THREE.Vector3(10, 0.4, 5.1);
  const camHome = new THREE.Vector3(10.0, 13.2, 16.8);
  camera.position.copy(camHome);
  camera.lookAt(camTarget);

  scene.add(new THREE.HemisphereLight(0xf2f6ff, 0x4a3824, 0.68));
  const sun = new THREE.DirectionalLight(0xffe6bc, 2.25);
  sun.position.set(7, 18, 9);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -0.00025;
  sun.shadow.camera.near = 1;
  sun.shadow.camera.far = 52;
  sun.shadow.camera.left = -18;
  sun.shadow.camera.right = 18;
  sun.shadow.camera.top = 16;
  sun.shadow.camera.bottom = -16;
  scene.add(sun);
  const rim = new THREE.DirectionalLight(0x8ec8ff, 0.38);
  rim.position.set(-11, 7, -7);
  scene.add(rim);
  const fill = new THREE.DirectionalLight(0xffd7a8, 0.28);
  fill.position.set(2, 6, 14);
  scene.add(fill);

  const loader = new GLTFLoader();
  const protos = {};
  await Promise.all(Object.entries(MODEL_FILES).map(async ([key, file]) => {
    const gltf = await loader.loadAsync("assets/models/" + file + ".glb");
    protos[key] = prepare(gltf.scene);
  }));

  const grassMap = makeGrassTexture();
  const dirtMap = makeDirtTexture();
  const stoneMap = makeStoneTexture();

  const ground = new THREE.Mesh(
    new THREE.PlaneGeometry(28, 18, 28, 18),
    new THREE.MeshStandardMaterial({ map: grassMap, roughness: 0.94, metalness: 0.02 })
  );
  ground.rotation.x = -Math.PI / 2;
  ground.position.set(10, 0, 5);
  ground.receiveShadow = true;
  scene.add(ground);

  const cliff = new THREE.Mesh(
    new THREE.BoxGeometry(28.8, 0.85, 18.8),
    new THREE.MeshStandardMaterial({ map: stoneMap, roughness: 0.92, color: 0x8a8474 })
  );
  cliff.position.set(10, -0.46, 5);
  cliff.receiveShadow = true;
  scene.add(cliff);

  const hills = new THREE.Group();
  [[-4, -2, 3.2, 0x3d5a34], [24, -1, 3.8, 0x355230], [-3, 12, 2.8, 0x456038], [23, 12, 3.4, 0x3a5530], [10, -4.5, 4.2, 0x314c2c]].forEach(([x, z, s, color], i) => {
    const hill = new THREE.Mesh(
      new THREE.SphereGeometry(s, 22, 14),
      new THREE.MeshStandardMaterial({ map: grassMap, color, roughness: 0.95 })
    );
    hill.position.set(x, -s * 0.55, z);
    hill.scale.set(1.4, 0.55, 1.1);
    hill.receiveShadow = true;
    hills.add(hill);
    if (i % 2 === 0) {
      const pine = cloneModel(protos.tree);
      pine.position.set(x + 0.6, 0.15, z + 0.4);
      pine.scale.setScalar(1.3);
      hills.add(pine);
    }
  });
  scene.add(hills);

  const pathSet = new Set(pathTiles.map(([c, r]) => c + "," + r));
  const pathGroup = new THREE.Group();
  pathTiles.forEach(([c, r]) => {
    const dirt = new THREE.Mesh(
      new THREE.PlaneGeometry(1.08, 1.08),
      new THREE.MeshStandardMaterial({ map: dirtMap, roughness: 0.88, color: 0x8d6840 })
    );
    dirt.rotation.x = -Math.PI / 2;
    dirt.position.set(c + 0.5, 0.012, r + 0.5);
    dirt.receiveShadow = true;
    pathGroup.add(dirt);
    const tile = cloneModel(protos.path);
    tile.position.set(c + 0.5, 0.02, r + 0.5);
    tile.rotation.y = ((c * 3 + r * 5) % 4) * 0.08;
    pathGroup.add(tile);
  });
  scene.add(pathGroup);

  const decor = new THREE.Group();
  const decorTiles = new Map();
  const lanternLights = [];
  for (let r = 0; r < config.ROWS; r++) {
    for (let c = 0; c < config.COLS; c++) {
      if (pathSet.has(c + "," + r)) continue;
      const group = new THREE.Group();
      const edge = c === 0 || r === 0 || c === config.COLS - 1 || r === config.ROWS - 1;
      const h = (c * 19 + r * 11) % 17;
      if (edge && (h === 0 || h === 4 || h === 9)) {
        const kind = h === 0 ? "tree" : h === 4 ? "treeOak" : "treeDead";
        const tree = cloneModel(protos[kind]);
        tree.position.set(0, 0, 0);
        tree.scale.setScalar(1.48 + ((c + r) % 3) * 0.1);
        tree.rotation.y = (c * 0.7 + r) % 6;
        group.add(tree);
      } else if (h === 2 || h === 8) {
        const bush = cloneModel(protos.bush);
        bush.position.set(((c % 3) - 1) * 0.12, 0, ((r % 3) - 1) * 0.1);
        bush.scale.setScalar(0.85 + (c % 3) * 0.08);
        group.add(bush);
      } else if (h === 5 || h === 7) {
        const rock = cloneModel(protos.rock);
        rock.position.set(0.08, 0, -0.06);
        rock.rotation.y = c * 0.4;
        rock.scale.setScalar(h === 7 ? 0.78 : 1);
        group.add(rock);
        if (h === 7) {
          const bush = cloneModel(protos.bush);
          bush.position.set(-0.16, 0, 0.12);
          bush.scale.setScalar(0.62);
          group.add(bush);
        }
      } else if (h === 1 || h === 6 || h === 11 || h === 14) {
        const tuft = cloneModel(protos.grass, false);
        tuft.position.set(-0.1, 0, 0.08);
        tuft.scale.setScalar(1.72);
        group.add(tuft);
        const tuft2 = cloneModel(protos.grass, false);
        tuft2.position.set(0.16, 0, -0.12);
        tuft2.rotation.y = 1.2;
        tuft2.scale.setScalar(1.18);
        group.add(tuft2);
        if (h === 6 || h === 14) {
          const flower = cloneModel(protos.flower, false);
          flower.position.set(0.02, 0, 0.04);
          flower.scale.setScalar(1.42);
          group.add(flower);
        }
      } else if (h === 3 || h === 12 || h === 15) {
        const pebble = cloneModel(protos.pebble, false);
        pebble.position.set(((c % 3) - 1) * 0.1, 0, ((r % 3) - 1) * 0.08);
        pebble.rotation.y = c * 0.5;
        group.add(pebble);
        const tuft = cloneModel(protos.grass, false);
        tuft.position.set(-0.14, 0, 0.1);
        tuft.scale.setScalar(1.22);
        group.add(tuft);
        const flower = cloneModel(protos.flower, false);
        flower.position.set(0.12, 0, -0.08);
        flower.scale.setScalar(1.32);
        group.add(flower);
      } else {
        const tuft = cloneModel(protos.grass, false);
        tuft.position.set(((c % 3) - 1) * 0.12, 0, ((r % 3) - 1) * 0.1);
        tuft.scale.setScalar(1.08 + (h % 3) * 0.14);
        tuft.rotation.y = c * 0.6;
        group.add(tuft);
        if (h % 2 === 0) {
          const pebble = cloneModel(protos.pebble, false);
          pebble.position.set(0.16, 0, -0.12);
          pebble.rotation.y = r * 0.4;
          group.add(pebble);
        } else {
          const flower = cloneModel(protos.flower, false);
          flower.position.set(-0.08, 0, 0.12);
          flower.scale.setScalar(1.22);
          group.add(flower);
        }
      }
      if ((c + r) % 3 === 0) {
        const patch = new THREE.Mesh(
          new THREE.CircleGeometry(0.22 + (h % 3) * 0.05, 10),
          new THREE.MeshStandardMaterial({
            color: h % 2 === 0 ? 0x6a4a28 : 0x3d5a28,
            roughness: 0.95,
            transparent: true,
            opacity: 0.55,
          })
        );
        patch.rotation.x = -Math.PI / 2;
        patch.position.set(((c % 3) - 1) * 0.08, 0.018, ((r % 3) - 1) * 0.07);
        group.add(patch);
      }
      if (!(edge && (h === 0 || h === 4 || h === 9))) {
        const extraTuft3 = cloneModel(protos.grass, false);
        extraTuft3.position.set(((c * 7 + r) % 5 - 2) * 0.07, 0, ((r * 3 + c) % 5 - 2) * 0.06);
        extraTuft3.rotation.y = c * 1.3 + r * 0.4;
        extraTuft3.scale.setScalar(0.82 + (h % 3) * 0.08);
        group.add(extraTuft3);
        const extraTuft = cloneModel(protos.grass, false);
        extraTuft.position.set(((c * 3 + r) % 5 - 2) * 0.08, 0, ((r * 5 + c) % 5 - 2) * 0.07);
        extraTuft.rotation.y = c * 0.9 + r;
        extraTuft.scale.setScalar(0.98 + (h % 4) * 0.1);
        group.add(extraTuft);
        const extraTuft2 = cloneModel(protos.grass, false);
        extraTuft2.position.set(0.18 - (c % 3) * 0.08, 0, -0.16 + (r % 3) * 0.07);
        extraTuft2.rotation.y = r * 1.1;
        extraTuft2.scale.setScalar(0.88);
        group.add(extraTuft2);
        if ((c + r) % 2 === 0) {
          const extraFlower = cloneModel(protos.flower, false);
          extraFlower.position.set(-0.16, 0, -0.1);
          extraFlower.scale.setScalar(1.12);
          group.add(extraFlower);
        } else {
          const extraPebble = cloneModel(protos.pebble, false);
          extraPebble.position.set(0.14, 0, 0.12);
          extraPebble.rotation.y = c * 0.7;
          group.add(extraPebble);
        }
      }
      if (group.children.length) {
        group.position.set(c + 0.5, 0, r + 0.5);
        decor.add(group);
        decorTiles.set(c + "," + r, group);
      }
    }
  }

  pathTiles.forEach(([c, r], i) => {
    if (i % 4 !== 1) return;
    const sides = [[0, -1], [0, 1], [-1, 0], [1, 0]];
    for (const [dc, dr] of sides) {
      const nc = c + dc;
      const nr = r + dr;
      if (nc < 0 || nr < 0 || nc >= config.COLS || nr >= config.ROWS) continue;
      if (pathSet.has(nc + "," + nr)) continue;
      if (decorTiles.has(nc + "," + nr) && decorTiles.get(nc + "," + nr).children.some((ch) => ch.userData.lantern)) continue;
      const lamp = cloneModel(protos.lantern);
      lamp.userData.lantern = true;
      lamp.position.set(nc + 0.5, 0, nr + 0.5);
      lamp.rotation.y = Math.atan2(-dc, -dr);
      decor.add(lamp);
      if (lanternLights.length < 6) {
        const light = new THREE.PointLight(0xffb15a, 1.15, 4.2, 2);
        light.position.set(nc + 0.5 + dc * -0.25, 1.05, nr + 0.5 + dr * -0.25);
        scene.add(light);
        lanternLights.push(light);
      }
      break;
    }
  });
  scene.add(decor);

  const portal = cloneModel(protos.portal);
  portal.position.set(0.5, 0, 1.5);
  portal.rotation.y = Math.PI / 2;
  portal.scale.setScalar(1.22);
  scene.add(portal);
  const portalLight = new THREE.PointLight(0x9a6cff, 2.4, 7, 2);
  portalLight.position.set(0.5, 1.3, 1.5);
  scene.add(portalLight);

  const fortress = cloneModel(protos.fortress);
  fortress.position.set(19.2, 0, 7.5);
  fortress.rotation.y = -Math.PI / 2;
  fortress.scale.setScalar(1.18);
  scene.add(fortress);
  const gateLight = new THREE.PointLight(0x7ad7ff, 1.1, 5, 2);
  gateLight.position.set(18.6, 1.4, 7.5);
  scene.add(gateLight);

  const hover = new THREE.Mesh(
    new THREE.BoxGeometry(0.92, 0.06, 0.92),
    new THREE.MeshStandardMaterial({ color: 0x3dcc8a, transparent: true, opacity: 0.42, emissive: 0x1d6b45 })
  );
  hover.visible = false;
  scene.add(hover);

  const rangeRing = new THREE.Mesh(
    new THREE.RingGeometry(0.92, 1, 48),
    new THREE.MeshBasicMaterial({ color: 0x3ee0ff, transparent: true, opacity: 0.55, side: THREE.DoubleSide })
  );
  rangeRing.rotation.x = -Math.PI / 2;
  rangeRing.visible = false;
  scene.add(rangeRing);

  const unitLayer = new THREE.Group();
  scene.add(unitLayer);
  const fxLayer = new THREE.Group();
  scene.add(fxLayer);

  const towerMeshes = new Map();
  const enemyMeshes = new Map();
  let heroMesh = null;
  let heroId = null;

  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  const groundPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
  const hit = new THREE.Vector3();

  const overlay = document.createElement("div");
  overlay.id = "world-overlay";
  canvas.parentElement.appendChild(overlay);

  function resize() {
    const w = canvas.clientWidth || 960;
    const h = canvas.clientHeight || 540;
    renderer.setSize(w, h, false);
    camera.aspect = w / Math.max(1, h);
    camera.updateProjectionMatrix();
  }

  function pick(clientX, clientY) {
    const rect = canvas.getBoundingClientRect();
    pointer.x = ((clientX - rect.left) / rect.width) * 2 - 1;
    pointer.y = -((clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(pointer, camera);
    if (!raycaster.ray.intersectPlane(groundPlane, hit)) return null;
    const x = hit.x * SIM;
    const y = hit.z * SIM;
    return { x, y, c: Math.floor(hit.x), r: Math.floor(hit.z) };
  }

  function ensureTower(tower) {
    let mesh = towerMeshes.get(tower.id);
    if (!mesh) {
      mesh = cloneModel(protos[tower.type]);
      mesh.userData.level = tower.level;
      mesh.scale.setScalar(TOWER_SCALE);
      unitLayer.add(mesh);
      towerMeshes.set(tower.id, mesh);
    }
    return mesh;
  }

  function ensureEnemy(enemy) {
    let mesh = enemyMeshes.get(enemy.id);
    if (!mesh) {
      mesh = cloneModel(protos[enemy.type]);
      const boss = config.ENEMIES[enemy.type].boss;
      mesh.scale.setScalar(boss ? BOSS_SCALE : ENEMY_SCALE);
      unitLayer.add(mesh);
      enemyMeshes.set(enemy.id, mesh);
    }
    return mesh;
  }

  function swingPart(mesh, name, value) {
    const part = mesh.getObjectByName(name);
    if (part) part.rotation.x = value;
  }

  function animateRig(mesh, time, moving, seed) {
    const amp = moving ? 0.62 : 0.1;
    const rate = moving ? 9.5 : 2.1;
    const swing = Math.sin(time * rate + seed) * amp;
    swingPart(mesh, "leg_l", swing);
    swingPart(mesh, "leg_r", -swing);
    swingPart(mesh, "greave_l", swing);
    swingPart(mesh, "greave_r", -swing);
    swingPart(mesh, "boot_l", swing);
    swingPart(mesh, "boot_r", -swing);
    swingPart(mesh, "arm_l", -swing * 0.7);
    swingPart(mesh, "arm_r", swing * 0.55);
    swingPart(mesh, "hand_l", -swing * 0.7);
    swingPart(mesh, "hand_r", swing * 0.55);
    swingPart(mesh, "cape", Math.sin(time * (moving ? 6.2 : 1.6) + seed) * (moving ? 0.18 : 0.06));
    swingPart(mesh, "haft", Math.sin(time * (moving ? 5.4 : 1.4) + seed) * (moving ? 0.08 : 0.03));
    swingPart(mesh, "staff", Math.sin(time * (moving ? 5.4 : 1.4) + seed) * (moving ? 0.1 : 0.04));
    swingPart(mesh, "spear", Math.sin(time * (moving ? 5.8 : 1.5) + seed) * (moving ? 0.1 : 0.03));
    swingPart(mesh, "fan", Math.sin(time * (moving ? 4.8 : 1.8) + seed) * (moving ? 0.16 : 0.08));
    mesh.userData.bob = moving ? Math.abs(Math.sin(time * rate + seed)) * 0.05 : Math.sin(time * 2.1 + seed) * 0.02;
  }

  function setFlash(mesh, on) {
    mesh.traverse((obj) => {
      if (!obj.isMesh || !obj.material) return;
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      mats.forEach((m) => {
        if (!m.emissive) return;
        if (on) {
          m.emissive.setHex(0xfff1c8);
          m.emissiveIntensity = 0.22;
        } else {
          m.emissive.copy(m.userData.baseEmissive);
          m.emissiveIntensity = m.userData.baseIntensity;
        }
      });
    });
  }

  function project(x, y, height) {
    const v = new THREE.Vector3(x, height, y);
    v.project(camera);
    const rect = canvas.getBoundingClientRect();
    const parent = canvas.parentElement.getBoundingClientRect();
    return {
      x: (v.x * 0.5 + 0.5) * rect.width + (rect.left - parent.left),
      y: (-v.y * 0.5 + 0.5) * rect.height + (rect.top - parent.top),
      visible: v.z < 1,
    };
  }

  function drawOverlay(state) {
    const bits = [];
    state.enemies.forEach((e) => {
      if (e.dead) return;
      const w = simToWorld(e.x, e.y);
      const p = project(w.x, w.z, config.ENEMIES[e.type].boss ? 1.55 : 1.15);
      if (!p.visible) return;
      const pct = Math.max(0, e.hp / e.maxHp);
      bits.push(`<div class="hp3d" style="left:${p.x}px;top:${p.y}px"><i style="width:${pct * 100}%"></i></div>`);
      if (config.ENEMIES[e.type].boss) {
        bits.push(`<div class="tag3d" style="left:${p.x}px;top:${p.y - 16}px">${config.ENEMIES[e.type].name}</div>`);
      }
    });
    if (state.hero && !state.hero.dead) {
      const w = simToWorld(state.hero.x, state.hero.y);
      const p = project(w.x, w.z, 1.4);
      if (p.visible) bits.push(`<div class="tag3d hero" style="left:${p.x}px;top:${p.y}px">${config.HEROES[state.hero.id].name}</div>`);
    }
    state.floats.forEach((f) => {
      const w = simToWorld(f.x, f.y);
      const p = project(w.x, w.z, 1.5);
      if (!p.visible) return;
      bits.push(`<div class="float3d" style="left:${p.x}px;top:${p.y}px;color:${f.color}">${f.text}</div>`);
    });
    overlay.innerHTML = bits.join("");
  }

  function syncDecor(state) {
    const occupied = new Set(state.towers.map((t) => t.c + "," + t.r));
    for (const [key, group] of decorTiles) group.visible = !occupied.has(key);
  }

  function syncUnits(state) {
    const liveTowers = new Set(state.towers.map((t) => t.id));
    for (const [id, mesh] of towerMeshes) {
      if (!liveTowers.has(id)) {
        unitLayer.remove(mesh);
        towerMeshes.delete(id);
      }
    }
    state.towers.forEach((tower) => {
      const mesh = ensureTower(tower);
      mesh.position.set(tower.c + 0.5, 0, tower.r + 0.5);
      const s = TOWER_SCALE + (tower.level - 1) * 0.03;
      mesh.scale.setScalar(s);
      if (tower.type === "beacon") mesh.rotation.y = state.time * 0.4;
      setFlash(mesh, tower.flash > 0);
    });

    const liveEnemies = new Set(state.enemies.filter((e) => !e.dead).map((e) => e.id));
    for (const [id, mesh] of enemyMeshes) {
      if (!liveEnemies.has(id)) {
        unitLayer.remove(mesh);
        enemyMeshes.delete(id);
      }
    }
    state.enemies.forEach((enemy) => {
      if (enemy.dead) return;
      const mesh = ensureEnemy(enemy);
      const w = simToWorld(enemy.x, enemy.y);
      mesh.position.set(w.x, 0, w.z);
      const ahead = simToWorld(enemy.x + 4, enemy.y);
      mesh.lookAt(ahead.x, 0, ahead.z);
      animateRig(mesh, state.time, true, enemy.id);
      mesh.position.y = mesh.userData.bob || 0;
      setFlash(mesh, enemy.hitFlash > 0);
    });

    if (state.hero) {
      if (heroId !== state.hero.id) {
        if (heroMesh) unitLayer.remove(heroMesh);
        heroMesh = cloneModel(protos[state.hero.id]);
        heroMesh.scale.setScalar(HERO_SCALE);
        unitLayer.add(heroMesh);
        heroId = state.hero.id;
      }
      const w = simToWorld(state.hero.x, state.hero.y);
      const moving = Math.hypot((state.hero.tx ?? state.hero.x) - state.hero.x, (state.hero.ty ?? state.hero.y) - state.hero.y) > 2;
      heroMesh.position.set(w.x, 0, w.z);
      heroMesh.visible = true;
      heroMesh.rotation.y = state.hero.facing >= 0 ? Math.PI / 2 : -Math.PI / 2;
      animateRig(heroMesh, state.time, moving && !state.hero.dead, 1.7);
      heroMesh.position.y = heroMesh.userData.bob || 0;
      heroMesh.traverse((obj) => {
        if (obj.isMesh && obj.material) {
          const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
          mats.forEach((m) => { m.transparent = true; m.opacity = state.hero.dead ? 0.35 : 1; });
        }
      });
    } else if (heroMesh) {
      heroMesh.visible = false;
    }
  }

  function syncFx(state) {
    while (fxLayer.children.length) fxLayer.remove(fxLayer.children[0]);
    state.shots.forEach((shot) => {
      if (shot.kind === "beam" || shot.kind === "rocket") {
        const a = simToWorld(shot.x, shot.y);
        const b = shot.kind === "beam"
          ? simToWorld(shot.tx, shot.ty)
          : { x: a.x + Math.cos(shot.ang) * 7, z: a.z + Math.sin(shot.ang) * 7 };
        const start = new THREE.Vector3(a.x, 0.95, a.z);
        const end = new THREE.Vector3(b.x, 0.75, b.z);
        const dir = new THREE.Vector3().subVectors(end, start);
        const len = dir.length();
        const beam = new THREE.Mesh(
          new THREE.CylinderGeometry(0.045, 0.045, len, 8),
          new THREE.MeshBasicMaterial({ color: shot.color || 0xffb347 })
        );
        beam.position.copy(start).add(end).multiplyScalar(0.5);
        beam.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.clone().normalize());
        fxLayer.add(beam);
      } else if (shot.x != null) {
        const w = simToWorld(shot.x, shot.y);
        const ball = new THREE.Mesh(
          new THREE.SphereGeometry(shot.kind === "arrow" ? 0.055 : 0.1, 10, 10),
          new THREE.MeshStandardMaterial({ color: shot.color || "#fff", emissive: shot.color || "#fff", emissiveIntensity: 0.9 })
        );
        ball.position.set(w.x, 0.75, w.z);
        fxLayer.add(ball);
      }
    });
    state.fields.forEach((f) => {
      const w = simToWorld(f.x, f.y);
      const disc = new THREE.Mesh(
        new THREE.CircleGeometry(f.r / SIM, 32),
        new THREE.MeshBasicMaterial({ color: 0x7ad7ff, transparent: true, opacity: 0.28, side: THREE.DoubleSide })
      );
      disc.rotation.x = -Math.PI / 2;
      disc.position.set(w.x, 0.05, w.z);
      fxLayer.add(disc);
    });
    state.particles.forEach((p) => {
      const w = simToWorld(p.x, p.y);
      const bit = new THREE.Mesh(
        new THREE.SphereGeometry(0.045, 6, 6),
        new THREE.MeshBasicMaterial({ color: p.color })
      );
      bit.position.set(w.x, 0.4 + (1 - p.life) * 0.6, w.z);
      fxLayer.add(bit);
    });
  }

  function draw(state, selectedTower) {
    resize();
    portal.rotation.y = Math.PI / 2 + Math.sin(state.time * 1.4) * 0.08;
    portalLight.intensity = 2.1 + Math.sin(state.time * 2.2) * 0.4;
    lanternLights.forEach((light, i) => {
      light.intensity = 1.05 + Math.sin(state.time * 3 + i) * 0.12;
    });
    if (state.hover && state.selectedTowerType && state.mode === "play") {
      hover.visible = true;
      hover.position.set(state.hover.c + 0.5, 0.07, state.hover.r + 0.5);
    } else {
      hover.visible = false;
    }
    if (selectedTower) {
      rangeRing.visible = true;
      rangeRing.position.set(selectedTower.c + 0.5, 0.05, selectedTower.r + 0.5);
      const range = (config.TOWERS[selectedTower.type].range + (selectedTower.level - 1) * 12) / SIM;
      rangeRing.scale.setScalar(range);
    } else {
      rangeRing.visible = false;
    }
    if (state.shake) {
      camera.position.set(
        camHome.x + (Math.random() - 0.5) * state.shake * 0.02,
        camHome.y + (Math.random() - 0.5) * state.shake * 0.015,
        camHome.z
      );
    } else {
      camera.position.copy(camHome);
    }
    camera.lookAt(camTarget);
    syncDecor(state);
    syncUnits(state);
    syncFx(state);
    renderer.render(scene, camera);
    drawOverlay(state);
  }

  resize();
  window.addEventListener("resize", resize);
  return { pick, draw, resize };
}
