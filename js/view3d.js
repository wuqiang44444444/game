import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

const SIM = 48;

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
  rock: "rock",
  path: "path_tile",
};

function simToWorld(x, y) {
  return { x: x / SIM, z: y / SIM };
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
      }
      return c;
    };
    if (Array.isArray(obj.material)) obj.material = obj.material.map(cloneMat);
    else if (obj.material) obj.material = cloneMat(obj.material);
  });
  return root;
}

function cloneModel(proto) {
  return prepare(proto.clone(true));
}

export async function createView(canvas, config, pathTiles) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.98;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x8eabc4);
  scene.fog = new THREE.Fog(0x8eabc4, 26, 52);

  const camera = new THREE.PerspectiveCamera(46, 1, 0.1, 140);
  const camTarget = new THREE.Vector3(10, 0.2, 5.1);
  camera.position.set(10.0, 13.6, 16.4);
  camera.lookAt(camTarget);

  scene.add(new THREE.HemisphereLight(0xd7ecff, 0x3d4a32, 0.85));
  const sun = new THREE.DirectionalLight(0xfff1d0, 1.7);
  sun.position.set(8, 18, 10);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.camera.near = 1;
  sun.shadow.camera.far = 50;
  sun.shadow.camera.left = -18;
  sun.shadow.camera.right = 18;
  sun.shadow.camera.top = 16;
  sun.shadow.camera.bottom = -16;
  scene.add(sun);
  const rim = new THREE.DirectionalLight(0x7ad7ff, 0.45);
  rim.position.set(-10, 8, -6);
  scene.add(rim);

  const loader = new GLTFLoader();
  const protos = {};
  await Promise.all(Object.entries(MODEL_FILES).map(async ([key, file]) => {
    const gltf = await loader.loadAsync("assets/models/" + file + ".glb");
    protos[key] = prepare(gltf.scene);
  }));

  const ground = new THREE.Mesh(
    new THREE.PlaneGeometry(28, 18),
    new THREE.MeshStandardMaterial({ color: 0x3f6b3a, roughness: 0.92, metalness: 0.02 })
  );
  ground.rotation.x = -Math.PI / 2;
  ground.position.set(10, 0, 5);
  ground.receiveShadow = true;
  scene.add(ground);

  const cliff = new THREE.Mesh(
    new THREE.BoxGeometry(28.6, 0.7, 18.6),
    new THREE.MeshStandardMaterial({ color: 0x2c3a2c, roughness: 0.95 })
  );
  cliff.position.set(10, -0.4, 5);
  cliff.receiveShadow = true;
  scene.add(cliff);

  const pathGroup = new THREE.Group();
  pathTiles.forEach(([c, r]) => {
    const tile = cloneModel(protos.path);
    tile.position.set(c + 0.5, 0.01, r + 0.5);
    tile.scale.set(1.05, 1, 1.05);
    pathGroup.add(tile);
  });
  scene.add(pathGroup);

  const decor = new THREE.Group();
  for (let r = 0; r < config.ROWS; r++) {
    for (let c = 0; c < config.COLS; c++) {
      if (pathTiles.some(([pc, pr]) => pc === c && pr === r)) continue;
      const h = (c * 19 + r * 11) % 17;
      if (h === 0 || h === 5) {
        const tree = cloneModel(protos.tree);
        tree.position.set(c + 0.5, 0, r + 0.5);
        tree.scale.setScalar(0.85 + ((c + r) % 3) * 0.08);
        tree.rotation.y = (c * 0.7 + r) % 6;
        decor.add(tree);
      } else if (h === 3) {
        const rock = cloneModel(protos.rock);
        rock.position.set(c + 0.35, 0, r + 0.6);
        decor.add(rock);
      }
    }
  }
  scene.add(decor);

  const portal = cloneModel(protos.portal);
  portal.position.set(0.5, 0, 1.5);
  portal.rotation.y = Math.PI / 2;
  scene.add(portal);

  const fortress = cloneModel(protos.fortress);
  fortress.position.set(19.2, 0, 7.5);
  fortress.rotation.y = -Math.PI / 2;
  scene.add(fortress);

  const hover = new THREE.Mesh(
    new THREE.BoxGeometry(0.92, 0.08, 0.92),
    new THREE.MeshStandardMaterial({ color: 0x3dcc8a, transparent: true, opacity: 0.45, emissive: 0x1d6b45 })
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
      mesh.scale.setScalar(1.35);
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
      mesh.scale.setScalar(boss ? 1.9 : 1.5);
      unitLayer.add(mesh);
      enemyMeshes.set(enemy.id, mesh);
    }
    return mesh;
  }

  function setFlash(mesh, on) {
    mesh.traverse((obj) => {
      if (!obj.isMesh || !obj.material) return;
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      mats.forEach((m) => {
        if (!m.emissive) return;
        if (on) {
          m.emissive.setHex(0xffffff);
          m.emissiveIntensity = 0.55;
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
      const p = project(w.x, w.z, config.ENEMIES[e.type].boss ? 2.3 : 1.55);
      if (!p.visible) return;
      const pct = Math.max(0, e.hp / e.maxHp);
      bits.push(`<div class="hp3d" style="left:${p.x}px;top:${p.y}px"><i style="width:${pct * 100}%"></i></div>`);
      if (config.ENEMIES[e.type].boss) {
        bits.push(`<div class="tag3d" style="left:${p.x}px;top:${p.y - 16}px">${config.ENEMIES[e.type].name}</div>`);
      }
    });
    if (state.hero && !state.hero.dead) {
      const w = simToWorld(state.hero.x, state.hero.y);
      const p = project(w.x, w.z, 2.05);
      if (p.visible) bits.push(`<div class="tag3d hero" style="left:${p.x}px;top:${p.y}px">${config.HEROES[state.hero.id].name}</div>`);
    }
    state.floats.forEach((f) => {
      const w = simToWorld(f.x, f.y);
      const p = project(w.x, w.z, 1.4);
      if (!p.visible) return;
      bits.push(`<div class="float3d" style="left:${p.x}px;top:${p.y}px;color:${f.color}">${f.text}</div>`);
    });
    overlay.innerHTML = bits.join("");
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
      const s = 1.35 + (tower.level - 1) * 0.1;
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
      mesh.position.y = Math.sin(state.time * 8 + enemy.id) * 0.03;
      const ahead = simToWorld(enemy.x + 4, enemy.y);
      mesh.lookAt(ahead.x, 0, ahead.z);
      setFlash(mesh, enemy.hitFlash > 0);
    });

    if (state.hero) {
      if (heroId !== state.hero.id) {
        if (heroMesh) unitLayer.remove(heroMesh);
        heroMesh = cloneModel(protos[state.hero.id]);
        heroMesh.scale.setScalar(1.7);
        unitLayer.add(heroMesh);
        heroId = state.hero.id;
      }
      const w = simToWorld(state.hero.x, state.hero.y);
      heroMesh.position.set(w.x, 0, w.z);
      heroMesh.visible = true;
      heroMesh.rotation.y = state.hero.facing >= 0 ? Math.PI / 2 : -Math.PI / 2;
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
        const start = new THREE.Vector3(a.x, 0.9, a.z);
        const end = new THREE.Vector3(b.x, 0.7, b.z);
        const dir = new THREE.Vector3().subVectors(end, start);
        const len = dir.length();
        const beam = new THREE.Mesh(
          new THREE.CylinderGeometry(0.05, 0.05, len, 6),
          new THREE.MeshBasicMaterial({ color: shot.color || 0xffb347 })
        );
        beam.position.copy(start).add(end).multiplyScalar(0.5);
        beam.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.clone().normalize());
        fxLayer.add(beam);
      } else if (shot.x != null) {
        const w = simToWorld(shot.x, shot.y);
        const ball = new THREE.Mesh(
          new THREE.SphereGeometry(shot.kind === "arrow" ? 0.06 : 0.1, 8, 8),
          new THREE.MeshStandardMaterial({ color: shot.color || "#fff", emissive: shot.color || "#fff", emissiveIntensity: 0.8 })
        );
        ball.position.set(w.x, 0.7, w.z);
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
        new THREE.BoxGeometry(0.08, 0.08, 0.08),
        new THREE.MeshBasicMaterial({ color: p.color })
      );
      bit.position.set(w.x, 0.4 + (1 - p.life) * 0.6, w.z);
      fxLayer.add(bit);
    });
  }

  function draw(state, selectedTower) {
    resize();
    portal.rotation.y = Math.PI / 2 + Math.sin(state.time * 1.4) * 0.08;
    if (state.hover && state.selectedTowerType && state.mode === "play") {
      hover.visible = true;
      hover.position.set(state.hover.c + 0.5, 0.06, state.hover.r + 0.5);
    } else {
      hover.visible = false;
    }
    if (selectedTower) {
      rangeRing.visible = true;
      rangeRing.position.set(selectedTower.c + 0.5, 0.04, selectedTower.r + 0.5);
      const range = (config.TOWERS[selectedTower.type].range + (selectedTower.level - 1) * 12) / SIM;
      rangeRing.scale.setScalar(range);
    } else {
      rangeRing.visible = false;
    }
    if (state.shake) {
      camera.position.x = 10.0 + (Math.random() - 0.5) * state.shake * 0.02;
      camera.position.y = 13.6 + (Math.random() - 0.5) * state.shake * 0.015;
    } else {
      camera.position.set(10.0, 13.6, 16.4);
    }
    camera.lookAt(camTarget);
    syncUnits(state);
    syncFx(state);
    renderer.render(scene, camera);
    drawOverlay(state);
  }

  resize();
  window.addEventListener("resize", resize);
  return { pick, draw, resize };
}
