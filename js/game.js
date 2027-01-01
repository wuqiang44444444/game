import { createView } from "./view3d.js";

const C = window.TD_CONFIG;
const SFX = window.AudioFX;
const canvas = document.getElementById("game");
const W = C.COLS * C.TILE;
const H = C.ROWS * C.TILE;
let view = null;

  const PATH_SET = new Set(C.PATH.map(([c, r]) => c + "," + r));
  const WAYPOINTS = C.PATH.map(([c, r]) => ({
    x: c * C.TILE + C.TILE / 2,
    y: r * C.TILE + C.TILE / 2,
  }));
  const PATH_SEGS = [];
  let PATH_LEN = 0;
  for (let i = 0; i < WAYPOINTS.length - 1; i++) {
    const a = WAYPOINTS[i];
    const b = WAYPOINTS[i + 1];
    const len = Math.hypot(b.x - a.x, b.y - a.y);
    PATH_SEGS.push({ a, b, len, start: PATH_LEN });
    PATH_LEN += len;
  }

  const ui = {
    gold: document.getElementById("gold"),
    lives: document.getElementById("lives"),
    wave: document.getElementById("wave"),
    diffLabel: document.getElementById("diff-label"),
    combo: document.getElementById("combo"),
    pop: document.getElementById("pop"),
    btnWave: document.getElementById("btn-wave"),
    btnChallenge: document.getElementById("btn-challenge"),
    btnSpeed: document.getElementById("btn-speed"),
    btnPause: document.getElementById("btn-pause"),
    btnMute: document.getElementById("btn-mute"),
    heroName: document.getElementById("hero-name"),
    heroTitle: document.getElementById("hero-title"),
    heroPortrait: document.getElementById("hero-portrait"),
    heroHp: document.getElementById("hero-hp"),
    heroHpText: document.getElementById("hero-hp-text"),
    heroXp: document.getElementById("hero-xp"),
    heroXpText: document.getElementById("hero-xp-text"),
    qName: document.getElementById("q-name"),
    wName: document.getElementById("w-name"),
    qCd: document.getElementById("q-cd"),
    wCd: document.getElementById("w-cd"),
    btnQ: document.getElementById("btn-q"),
    btnW: document.getElementById("btn-w"),
    towerCards: document.getElementById("tower-cards"),
    inspect: document.getElementById("inspect"),
    inspectName: document.getElementById("inspect-name"),
    inspectDesc: document.getElementById("inspect-desc"),
    btnUpgrade: document.getElementById("btn-upgrade"),
    btnHold: document.getElementById("btn-hold"),
    btnSell: document.getElementById("btn-sell"),
    gearShop: document.getElementById("gear-shop"),
    overlayTitle: document.getElementById("overlay-title"),
    overlayDiff: document.getElementById("overlay-diff"),
    overlayHero: document.getElementById("overlay-hero"),
    overlayPause: document.getElementById("overlay-pause"),
    overlayResult: document.getElementById("overlay-result"),
    resultEyebrow: document.getElementById("result-eyebrow"),
    resultTitle: document.getElementById("result-title"),
    resultText: document.getElementById("result-text"),
    banner: document.getElementById("banner"),
    toast: document.getElementById("toast"),
    heroCards: document.getElementById("hero-cards"),
    diffCards: document.getElementById("diff-cards"),
  };

  let nextId = 1;
  const state = {
    mode: "title",
    difficulty: "medium",
    gold: 300,
    lives: 20,
    wave: 0,
    waveActive: false,
    spawnQueue: [],
    spawnTimer: 0,
    speed: 1,
    paused: false,
    selectedTowerType: null,
    selectedTowerId: null,
    hover: null,
    towers: [],
    enemies: [],
    shots: [],
    particles: [],
    floats: [],
    fields: [],
    hero: null,
    combo: 0,
    comboTimer: 0,
    shake: 0,
    time: 0,
    kills: 0,
    leaked: 0,
    bannerTimer: 0,
    toastTimer: 0,
    betweenTimer: 0,
    popMax: 8,
    challengeActive: false,
    items: {},
  };

  function uid() { return nextId++; }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function dist(a, b) { return Math.hypot(a.x - b.x, a.y - b.y); }
  function tileCenter(c, r) { return { x: c * C.TILE + C.TILE / 2, y: r * C.TILE + C.TILE / 2 }; }
  function posOnPath(d) {
    const t = clamp(d, 0, PATH_LEN);
    for (const seg of PATH_SEGS) {
      if (t <= seg.start + seg.len || seg === PATH_SEGS[PATH_SEGS.length - 1]) {
        const u = seg.len ? (t - seg.start) / seg.len : 0;
        return { x: seg.a.x + (seg.b.x - seg.a.x) * u, y: seg.a.y + (seg.b.y - seg.a.y) * u };
      }
    }
    return { ...WAYPOINTS[WAYPOINTS.length - 1] };
  }

  function towerStats(tower) {
    const base = C.TOWERS[tower.type];
    const lv = tower.level;
    return {
      range: base.range + (lv - 1) * 12,
      damage: base.damage * (1 + (lv - 1) * 0.55),
      rate: Math.max(0.16, base.rate * (1 - (lv - 1) * 0.12)),
      splash: base.splash ? base.splash + (lv - 1) * 8 : 0,
      slow: base.slow ? Math.min(0.62, base.slow + (lv - 1) * 0.08) : 0,
      buff: base.buff ? base.buff + (lv - 1) * 0.08 : 0,
      upgradeCost: Math.round(base.cost * (0.8 + lv * 0.55)),
      sellValue: Math.round((tower.spent || base.cost) * 0.8),
    };
  }

  function heroStats(hero) {
    const base = C.HEROES[hero.id];
    const lv = hero.level;
    const items = state.items || {};
    return {
      maxHp: Math.round(base.hp * (1 + (lv - 1) * 0.12)) + (items.armor ? 80 : 0),
      damage: base.damage * (1 + (lv - 1) * 0.14) * (items.blade ? 1.18 : 1),
      range: base.range + (lv - 1) * 3,
      speed: base.speed + (lv - 1) * 2,
      rate: Math.max(0.28, base.rate * (1 - (lv - 1) * 0.03)),
      cdMul: items.seal ? 0.85 : 1,
    };
  }

  function setMultiplier() {
    const owned = new Set(state.towers.map((t) => t.type));
    let mul = 1;
    (C.SETS || []).forEach((set) => {
      if (set.need.every((id) => owned.has(id))) mul *= set.mul;
    });
    return mul;
  }

  function activeSets() {
    const owned = new Set(state.towers.map((t) => t.type));
    return (C.SETS || []).filter((set) => set.need.every((id) => owned.has(id)));
  }

  function xpNeed(level) { return 28 + level * 18; }
  function diff() { return C.DIFFICULTIES[state.difficulty] || C.DIFFICULTIES.medium; }
  const TOWER_MAX = 5;
  const HERO_MAX = 20;

  function showBanner(text) {
    ui.banner.textContent = text;
    ui.banner.classList.remove("hidden");
    state.bannerTimer = 1.8;
  }
  function showToast(text) {
    ui.toast.textContent = text;
    ui.toast.classList.remove("hidden");
    state.toastTimer = 1.6;
  }

  function burst(x, y, color, n, speed) {
    for (let i = 0; i < n; i++) {
      const a = Math.random() * Math.PI * 2;
      const s = (speed || 80) * (0.4 + Math.random());
      state.particles.push({
        x, y, vx: Math.cos(a) * s, vy: Math.sin(a) * s,
        life: 0.35 + Math.random() * 0.35, max: 0.7, color, size: 2 + Math.random() * 3,
      });
    }
  }
  function floater(x, y, text, color) {
    state.floats.push({ x, y, text, color, life: 0.9 });
  }

  function resetGame(heroId) {
    const d = diff();
    state.mode = "play";
    state.gold = d.gold;
    state.lives = d.lives;
    state.wave = 0;
    state.waveActive = false;
    state.spawnQueue = [];
    state.spawnTimer = 0;
    state.speed = 1;
    state.paused = false;
    state.selectedTowerType = null;
    state.selectedTowerId = null;
    state.towers = [];
    state.enemies = [];
    state.shots = [];
    state.particles = [];
    state.floats = [];
    state.fields = [];
    state.combo = 0;
    state.comboTimer = 0;
    state.shake = 0;
    state.time = 0;
    state.kills = 0;
    state.leaked = 0;
    state.betweenTimer = 0;
    state.popMax = 8;
    state.challengeActive = false;
    state.items = {};
    const base = C.HEROES[heroId];
    const start = tileCenter(18, 8);
    state.hero = {
      id: heroId,
      x: start.x, y: start.y, tx: start.x, ty: start.y,
      hp: base.hp, maxHp: base.hp, level: 1, xp: 0,
      cd: 0, q: 0, w: 0, facing: -1, dead: 0, attackFlash: 0,
    };
    ui.overlayTitle.classList.add("hidden");
    ui.overlayDiff.classList.add("hidden");
    ui.overlayHero.classList.add("hidden");
    ui.overlayPause.classList.add("hidden");
    ui.overlayResult.classList.add("hidden");
    showBanner("布阵完毕，点「开始波次」");
    syncHud();
  }

  function canPlace(c, r) {
    if (c < 0 || r < 0 || c >= C.COLS || r >= C.ROWS) return false;
    if (PATH_SET.has(c + "," + r)) return false;
    return !state.towers.some((t) => t.c === c && t.r === r);
  }

  function placeTower(type, c, r) {
    const def = C.TOWERS[type];
    if (!def || !canPlace(c, r) || state.gold < def.cost) return false;
    if (state.towers.length >= state.popMax) {
      showToast("兵符不足，先击破首领或完成试炼");
      return false;
    }
    state.gold -= def.cost;
    state.towers.push({
      id: uid(), type, c, r, level: 1, cd: 0, spent: def.cost, flash: 0, merit: 0, hold: false,
    });
    SFX.place();
    burst(c * C.TILE + 24, r * C.TILE + 24, def.color, 10, 70);
    syncHud();
    return true;
  }

  function startWave() {
    if (state.mode !== "play" || state.waveActive || state.challengeActive || state.wave >= C.WAVES.length) return false;
    if (state.betweenTimer > 0) {
      const early = Math.round(state.betweenTimer * 3 * diff().goldMul);
      if (early > 0) {
        addGold(early);
        showToast("提前迎敌 +" + early + " 金");
      }
    }
    state.wave += 1;
    state.waveActive = true;
    state.betweenTimer = 0;
    const wave = C.WAVES[state.wave - 1];
    const queue = [];
    const d = diff();
    wave.forEach((group) => {
      const boss = C.ENEMIES[group.type].boss;
      const count = boss ? group.count : Math.max(1, Math.round(group.count * d.count));
      for (let i = 0; i < count; i++) queue.push({ type: group.type, gap: group.gap });
    });
    if (state.wave >= C.WAVES.length) {
      queue.push({ type: "beast", gap: 1.1 });
      queue.push({ type: "dong", gap: 1.2 });
    }
    state.spawnQueue = queue;
    state.spawnTimer = 0.2;
    const boss = queue.some((q) => C.ENEMIES[q.type].boss);
    showBanner(state.wave >= C.WAVES.length ? "第 100 波 · 终焉来袭" : boss ? "第 " + state.wave + " 波 · 首领来袭" : "第 " + state.wave + " 波");
    SFX.wave();
    syncHud();
    return true;
  }

  function spawnEnemy(type, extra) {
    const def = C.ENEMIES[type];
    const d = diff();
    const scale = (1 + (Math.max(1, state.wave) - 1) * d.hpScale) * d.hp * (extra && extra.hpMul ? extra.hpMul : 1);
    const p = posOnPath(0);
    state.enemies.push({
      id: uid(), type, dist: 0, x: p.x, y: p.y,
      hp: Math.round(def.hp * scale), maxHp: Math.round(def.hp * scale),
      speed: def.speed * d.speed, slow: 0, slowTimer: 0, hitFlash: 0, dead: false,
      challenge: !!(extra && extra.challenge),
    });
  }

  function startChallenge() {
    if (state.mode !== "play" || state.waveActive || state.challengeActive || state.wave < 1 || state.wave >= C.WAVES.length) return false;
    state.challengeActive = true;
    state.betweenTimer = 0;
    const d = diff();
    const count = Math.max(4, Math.round((6 + Math.floor(state.wave / 8)) * d.count));
    const queue = [];
    for (let i = 0; i < count; i++) queue.push({ type: i % 3 === 0 ? "iron" : i % 2 === 0 ? "mage" : "orc", gap: 0.45, challenge: true });
    if (state.wave >= 10) queue.push({ type: "beast", gap: 1, challenge: true });
    state.spawnQueue = queue;
    state.spawnTimer = 0.2;
    showBanner("试炼开始 · 守住可获兵符");
    SFX.wave();
    syncHud();
    return true;
  }

  function addGold(n, x, y) {
    state.gold += n;
    if (x != null) floater(x, y - 10, "+" + n, "#e8c36a");
    SFX.gold();
  }

  function grantXp(n) {
    const hero = state.hero;
    if (!hero || hero.dead) return;
    hero.xp += n;
    while (hero.xp >= xpNeed(hero.level) && hero.level < HERO_MAX) {
      hero.xp -= xpNeed(hero.level);
      hero.level += 1;
      const st = heroStats(hero);
      hero.maxHp = st.maxHp;
      hero.hp = Math.min(st.maxHp, hero.hp + 40);
      SFX.level();
      showBanner(C.HEROES[hero.id].name + " 升至 " + hero.level + " 级");
      burst(hero.x, hero.y, "#e8c36a", 18, 120);
    }
  }

  function grantMerit(towerId, amount) {
    const tower = state.towers.find((t) => t.id === towerId);
    if (!tower) return;
    tower.merit = (tower.merit || 0) + amount;
    const stars = C.MERIT_STARS || [10, 24, 44, 70];
    while (tower.level < TOWER_MAX && tower.merit >= stars[tower.level - 1]) {
      tower.level += 1;
      showToast(C.TOWERS[tower.type].name + " 战功升至 " + tower.level + " 级");
      burst(tower.c * C.TILE + 24, tower.r * C.TILE + 24, "#e8c36a", 12, 80);
    }
  }

  function killEnemy(e, source, towerId) {
    if (e.dead) return;
    e.dead = true;
    const def = C.ENEMIES[e.type];
    state.kills += 1;
    state.combo += 1;
    state.comboTimer = 1.6;
    const bonus = state.combo >= 8 ? 3 : state.combo >= 4 ? 1 : 0;
    addGold(Math.max(1, Math.round((def.gold + bonus) * diff().goldMul)), e.x, e.y);
    grantXp(def.xp);
    if (towerId) grantMerit(towerId, def.boss ? 8 : 2);
    burst(e.x, e.y, def.color, def.boss ? 28 : 12, def.boss ? 160 : 90);
    if (def.boss) {
      state.shake = 10;
      state.popMax += 2;
      showBanner(def.name + " 倒下！兵符 +2");
    }
    SFX.kill();
    if (source === "hero") floater(e.x, e.y - 22, "斩", "#3dcc8a");
  }

  function damageEnemy(e, amount, opts) {
    if (!e || e.dead) return;
    const def = C.ENEMIES[e.type];
    let dmg = amount;
    if (def.armor && !(opts && opts.magic)) dmg *= 1 - def.armor;
    e.hp -= dmg;
    e.hitFlash = 0.12;
    floater(e.x + (Math.random() * 10 - 5), e.y - 16, Math.round(dmg).toString(), opts && opts.magic ? "#c9b6ff" : "#fff");
    SFX.hit();
    if (opts && opts.slow) {
      const resist = def.slowResist || 0;
      e.slow = Math.max(e.slow, opts.slow * (1 - resist));
      e.slowTimer = Math.max(e.slowTimer, opts.slowTime || 1.2);
    }
    if (e.hp <= 0) killEnemy(e, opts && opts.hero ? "hero" : "tower", opts && opts.towerId);
  }

  function enemiesInRange(x, y, range) {
    return state.enemies.filter((e) => !e.dead && dist(e, { x, y }) <= range);
  }

  function pickTarget(x, y, range) {
    let best = null;
    for (const e of state.enemies) {
      if (e.dead) continue;
      if (dist(e, { x, y }) <= range && (!best || e.dist > best.dist)) best = e;
    }
    return best;
  }

  function densestPoint(rangeFromHero) {
    const hero = state.hero;
    let best = null;
    let bestCount = 0;
    for (const e of state.enemies) {
      if (e.dead) continue;
      if (rangeFromHero && dist(e, hero) > rangeFromHero) continue;
      const count = enemiesInRange(e.x, e.y, 70).length;
      if (count > bestCount) { bestCount = count; best = e; }
    }
    return best;
  }

  function buffAt(c, r) {
    let buff = 0;
    const p = tileCenter(c, r);
    for (const t of state.towers) {
      const st = towerStats(t);
      if (!st.buff) continue;
      if (dist(p, tileCenter(t.c, t.r)) <= st.range) buff = Math.max(buff, st.buff);
    }
    return buff;
  }

  function fireTower(tower, target) {
    const def = C.TOWERS[tower.type];
    const st = towerStats(tower);
    const origin = tileCenter(tower.c, tower.r);
    const dmg = st.damage * setMultiplier();
    tower.flash = 0.12;
    if (def.projectile === "beam") {
      SFX.magic();
      state.shots.push({ kind: "beam", x: origin.x, y: origin.y, tx: target.x, ty: target.y, life: 0.12, color: def.color });
      damageEnemy(target, dmg, { magic: true, towerId: tower.id });
      return;
    }
    if (def.projectile === "frost") {
      SFX.magic();
      for (const e of enemiesInRange(origin.x, origin.y, st.range)) {
        damageEnemy(e, dmg, { magic: true, slow: st.slow, slowTime: 1.1, towerId: tower.id });
      }
      state.fields.push({ x: origin.x, y: origin.y, r: st.range, life: 0.25, color: "rgba(122,215,255,0.25)" });
      return;
    }
    SFX.shoot();
    state.shots.push({
      kind: def.projectile, x: origin.x, y: origin.y, tx: target.id,
      speed: def.projectile === "arrow" ? 420 : 280,
      damage: dmg, splash: st.splash, color: def.color, magic: def.projectile !== "arrow",
      life: 1, towerId: tower.id,
    });
  }

  function toggleHold(tower) {
    if (!tower) return false;
    tower.hold = !tower.hold;
    showToast(C.TOWERS[tower.type].name + (tower.hold ? " 停手，战功留给旁塔" : " 恢复开火"));
    syncHud();
    return true;
  }

  function buyItem(id) {
    const item = C.ITEMS[id];
    if (!item || state.mode !== "play" || state.items[id]) return false;
    if (state.gold < item.cost) return false;
    state.gold -= item.cost;
    state.items[id] = true;
    if (state.hero) {
      const st = heroStats(state.hero);
      state.hero.maxHp = st.maxHp;
      if (id === "armor") state.hero.hp = Math.min(st.maxHp, state.hero.hp + 80);
    }
    showToast("购得 " + item.name);
    SFX.upgrade();
    syncHud();
    return true;
  }

  function castAbility(slot) {
    const hero = state.hero;
    if (!hero || hero.dead || state.mode !== "play" || state.paused) return false;
    const def = C.HEROES[hero.id];
    if (slot === "q" && hero.q > 0) return false;
    if (slot === "w" && hero.w > 0) return false;
    SFX.ability();
    state.shake = 6;
    if (hero.id === "guanyu" && slot === "q") {
      hero.q = def.q.cd * heroStats(hero).cdMul;
      state.fields.push({ x: hero.x, y: hero.y, r: 78, life: 0.28, color: "rgba(61,204,138,0.35)" });
      for (const e of enemiesInRange(hero.x, hero.y, 78)) damageEnemy(e, 46 + hero.level * 8, { hero: true });
      burst(hero.x, hero.y, def.color, 20, 140);
    } else if (hero.id === "guanyu" && slot === "w") {
      hero.w = def.w.cd * heroStats(hero).cdMul;
      const t = pickTarget(hero.x, hero.y, 220) || densestPoint(260);
      if (t) {
        hero.x = t.x; hero.y = t.y; hero.tx = t.x; hero.ty = t.y;
        for (const e of enemiesInRange(hero.x, hero.y, 70)) damageEnemy(e, 38 + hero.level * 6, { hero: true });
        burst(hero.x, hero.y, "#e8c36a", 16, 150);
      }
    } else if (hero.id === "jaina" && slot === "q") {
      hero.q = def.q.cd * heroStats(hero).cdMul;
      state.fields.push({ x: hero.x, y: hero.y, r: 120, life: 0.35, color: "rgba(122,215,255,0.3)" });
      for (const e of enemiesInRange(hero.x, hero.y, 120)) damageEnemy(e, 28 + hero.level * 5, { hero: true, magic: true, slow: 0.55, slowTime: 2.2 });
    } else if (hero.id === "jaina" && slot === "w") {
      hero.w = def.w.cd * heroStats(hero).cdMul;
      const t = densestPoint(280) || pickTarget(hero.x, hero.y, 280);
      if (t) {
        state.fields.push({ x: t.x, y: t.y, r: 90, life: 1.4, color: "rgba(122,215,255,0.22)", dps: 22 + hero.level * 4, slow: 0.4, tick: 0 });
      }
    } else if (hero.id === "zhuge" && slot === "q") {
      hero.q = def.q.cd * heroStats(hero).cdMul;
      const t = densestPoint(300) || pickTarget(hero.x, hero.y, 300);
      if (t) state.fields.push({ x: t.x, y: t.y, r: 86, life: 3.2, color: "rgba(232,195,106,0.22)", slow: 0.6, tick: 0 });
    } else if (hero.id === "zhuge" && slot === "w") {
      hero.w = def.w.cd * heroStats(hero).cdMul;
      const t = pickTarget(hero.x, hero.y, 320);
      const ang = t ? Math.atan2(t.y - hero.y, t.x - hero.x) : 0;
      state.shots.push({ kind: "rocket", x: hero.x, y: hero.y, ang, life: 0.45, damage: 54 + hero.level * 8 });
      for (const e of state.enemies) {
        if (e.dead) continue;
        const dx = e.x - hero.x, dy = e.y - hero.y;
        const proj = dx * Math.cos(ang) + dy * Math.sin(ang);
        const perp = Math.abs(-dx * Math.sin(ang) + dy * Math.cos(ang));
        if (proj > 0 && proj < 340 && perp < 28) damageEnemy(e, 54 + hero.level * 8, { hero: true, magic: true });
      }
    }
    syncHud();
    return true;
  }

  function update(dt) {
    if (state.mode !== "play" || state.paused) return;
    state.time += dt;
    if (state.bannerTimer > 0) {
      state.bannerTimer -= dt;
      if (state.bannerTimer <= 0) ui.banner.classList.add("hidden");
    }
    if (state.toastTimer > 0) {
      state.toastTimer -= dt;
      if (state.toastTimer <= 0) ui.toast.classList.add("hidden");
    }
    if (state.comboTimer > 0) {
      state.comboTimer -= dt;
      if (state.comboTimer <= 0) state.combo = 0;
    }
    state.shake = Math.max(0, state.shake - dt * 18);

    if (state.waveActive || state.challengeActive) {
      state.spawnTimer -= dt;
      while (state.spawnQueue.length && state.spawnTimer <= 0) {
        const next = state.spawnQueue.shift();
        spawnEnemy(next.type, next);
        state.spawnTimer += next.gap;
      }
    }

    for (const e of state.enemies) {
      if (e.dead) continue;
      e.hitFlash = Math.max(0, e.hitFlash - dt);
      if (e.slowTimer > 0) {
        e.slowTimer -= dt;
        if (e.slowTimer <= 0) e.slow = 0;
      }
      const spd = e.speed * (1 - e.slow);
      e.dist += spd * dt;
      const p = posOnPath(e.dist);
      e.x = p.x; e.y = p.y;
      if (e.dist >= PATH_LEN) {
        e.dead = true;
        const leak = C.ENEMIES[e.type].leak;
        state.lives -= leak;
        state.leaked += leak;
        SFX.leak();
        state.shake = 8;
        floater(e.x, e.y, "-" + leak + " 城防", "#ff5a6a");
        if (state.lives <= 0) return endGame(false);
      }
    }

    for (const tower of state.towers) {
      tower.flash = Math.max(0, tower.flash - dt);
      const def = C.TOWERS[tower.type];
      if (def.projectile === "none" || tower.hold) continue;
      const st = towerStats(tower);
      const haste = 1 + buffAt(tower.c, tower.r);
      tower.cd -= dt * haste;
      if (tower.cd > 0) continue;
      const origin = tileCenter(tower.c, tower.r);
      if (def.projectile === "frost") {
        if (enemiesInRange(origin.x, origin.y, st.range).length) {
          fireTower(tower, origin);
          tower.cd = st.rate;
        }
      } else {
        const target = pickTarget(origin.x, origin.y, st.range);
        if (target) {
          fireTower(tower, target);
          tower.cd = st.rate;
        }
      }
    }

    for (const shot of state.shots) {
      if (shot.kind === "beam" || shot.kind === "rocket") {
        shot.life -= dt;
        continue;
      }
      const target = state.enemies.find((e) => e.id === shot.tx && !e.dead);
      if (!target) { shot.life = 0; continue; }
      const d = dist(shot, target);
      const step = shot.speed * dt;
      if (d <= step + 8) {
        if (shot.splash) {
          for (const e of enemiesInRange(target.x, target.y, shot.splash)) {
            damageEnemy(e, shot.damage, { magic: shot.magic, towerId: shot.towerId });
          }
          burst(target.x, target.y, shot.color, 8, 70);
        } else {
          damageEnemy(target, shot.damage, { magic: shot.magic, hero: shot.hero, towerId: shot.towerId });
        }
        shot.life = 0;
      } else {
        shot.x += ((target.x - shot.x) / d) * step;
        shot.y += ((target.y - shot.y) / d) * step;
        shot.life = 1;
      }
    }
    state.shots = state.shots.filter((s) => s.life > 0);

    for (const f of state.fields) {
      f.life -= dt;
      if (f.dps || f.slow) {
        f.tick = (f.tick || 0) - dt;
        if (f.tick <= 0) {
          f.tick = 0.35;
          for (const e of enemiesInRange(f.x, f.y, f.r)) {
            if (f.dps) damageEnemy(e, f.dps * 0.35, { hero: true, magic: true, slow: f.slow, slowTime: 0.6 });
            else if (f.slow) {
              e.slow = Math.max(e.slow, f.slow * (1 - (C.ENEMIES[e.type].slowResist || 0)));
              e.slowTimer = Math.max(e.slowTimer, 0.5);
            }
          }
        }
      }
    }
    state.fields = state.fields.filter((f) => f.life > 0);

    updateHero(dt);

    for (const p of state.particles) {
      p.life -= dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.vx *= 0.96;
      p.vy *= 0.96;
    }
    state.particles = state.particles.filter((p) => p.life > 0);
    for (const f of state.floats) {
      f.life -= dt;
      f.y -= 28 * dt;
    }
    state.floats = state.floats.filter((f) => f.life > 0);
    state.enemies = state.enemies.filter((e) => !e.dead);

    if (state.challengeActive && !state.spawnQueue.length && !state.enemies.length) {
      state.challengeActive = false;
      const bonus = Math.round((36 + state.wave * 6) * diff().goldMul);
      addGold(bonus);
      state.popMax += 1;
      state.towers.forEach((t) => grantMerit(t.id, 4));
      showBanner("试炼完成  +" + bonus + " 金 · 兵符 +1");
      state.betweenTimer = 8;
    }
    if (state.waveActive && !state.challengeActive && !state.spawnQueue.length && !state.enemies.length) {
      state.waveActive = false;
      const bonus = Math.round((24 + state.wave * 5) * diff().goldMul);
      addGold(bonus);
      showBanner("波次肃清  +" + bonus + " 金");
      if (state.wave >= C.WAVES.length) return endGame(true);
      state.betweenTimer = 8;
    }
    if (!state.waveActive && state.betweenTimer > 0 && state.wave > 0 && state.wave < C.WAVES.length) {
      state.betweenTimer -= dt;
      if (state.betweenTimer <= 0) startWave();
    }
    syncHud();
  }

  function updateHero(dt) {
    const hero = state.hero;
    if (!hero) return;
    if (hero.dead > 0) {
      hero.dead -= dt;
      if (hero.dead <= 0) {
        const st = heroStats(hero);
        hero.hp = st.maxHp;
        hero.maxHp = st.maxHp;
        const home = tileCenter(18, 8);
        hero.x = home.x; hero.y = home.y; hero.tx = home.x; hero.ty = home.y;
        showToast("英雄重返战场");
      }
      return;
    }
    const st = heroStats(hero);
    hero.maxHp = st.maxHp;
    hero.q = Math.max(0, hero.q - dt);
    hero.w = Math.max(0, hero.w - dt);
    hero.cd = Math.max(0, hero.cd - dt);
    hero.attackFlash = Math.max(0, hero.attackFlash - dt);
    const dx = hero.tx - hero.x, dy = hero.ty - hero.y;
    const d = Math.hypot(dx, dy);
    if (d > 3) {
      hero.x += (dx / d) * st.speed * dt;
      hero.y += (dy / d) * st.speed * dt;
      hero.facing = dx >= 0 ? 1 : -1;
    }
    const target = pickTarget(hero.x, hero.y, st.range + 8);
    if (target && hero.cd <= 0) {
      hero.cd = st.rate;
      hero.attackFlash = 0.12;
      if (C.HEROES[hero.id].range > 60) {
        state.shots.push({
          kind: "orb", x: hero.x, y: hero.y, tx: target.id, speed: 340,
          damage: st.damage, splash: 0, color: C.HEROES[hero.id].color, magic: true, hero: true,
          life: 1,
        });
      } else {
        damageEnemy(target, st.damage, { hero: true });
        burst(target.x, target.y, C.HEROES[hero.id].color, 6, 60);
      }
    }
    for (const e of state.enemies) {
      if (e.dead) continue;
      if (dist(e, hero) < C.ENEMIES[e.type].radius + 16) {
        hero.hp -= (C.ENEMIES[e.type].boss ? 22 : 10) * dt;
      }
    }
    if (hero.hp <= 0) {
      hero.hp = 0;
      hero.dead = 7;
      burst(hero.x, hero.y, "#ff5a6a", 16, 100);
      showToast("英雄倒下，即将重返");
    }
  }

  function endGame(win) {
    state.mode = win ? "won" : "lost";
    ui.overlayResult.classList.remove("hidden");
    ui.resultEyebrow.textContent = win ? "大捷" : "城破";
    ui.resultTitle.textContent = win ? "裂隙暂封" : "防线失守";
    ui.resultText.textContent = win
      ? "一百波敌军尽灭。斩获 " + state.kills + "，余城防 " + state.lives + "。"
      : "敌军攻入城关。坚持到第 " + state.wave + " 波，斩获 " + state.kills + "。";
    if (win) SFX.win(); else SFX.lose();
    ui.banner.classList.add("hidden");
    syncHud();
  }

  function draw() {
    if (!view) return;
    const selected = state.towers.find((t) => t.id === state.selectedTowerId) || null;
    view.draw(state, selected);
  }

  function drawMap() {
    for (let r = 0; r < C.ROWS; r++) {
      for (let c = 0; c < C.COLS; c++) {
        const path = PATH_SET.has(c + "," + r);
        const shade = ((c * 13 + r * 7) % 5) * 4;
        ctx.fillStyle = path ? "#4a3b28" : `rgb(${18 + shade}, ${52 + shade}, ${38 + shade})`;
        ctx.fillRect(c * C.TILE, r * C.TILE, C.TILE, C.TILE);
        if (!path) {
          ctx.fillStyle = "rgba(255,255,255,0.035)";
          ctx.fillRect(c * C.TILE, r * C.TILE, C.TILE, 1);
          const h = (c * 19 + r * 11) % 17;
          if (h === 0) {
            ctx.fillStyle = "#1f4a32";
            ctx.beginPath(); ctx.arc(c * C.TILE + 16, r * C.TILE + 28, 8, 0, Math.PI * 2); ctx.fill();
            ctx.fillStyle = "#2f6a44";
            ctx.beginPath(); ctx.arc(c * C.TILE + 22, r * C.TILE + 22, 7, 0, Math.PI * 2); ctx.fill();
          } else if (h === 3) {
            ctx.fillStyle = "#3a4658";
            ctx.fillRect(c * C.TILE + 30, r * C.TILE + 30, 8, 6);
          }
        } else {
          ctx.strokeStyle = "rgba(232,195,106,0.12)";
          ctx.strokeRect(c * C.TILE + 4, r * C.TILE + 4, C.TILE - 8, C.TILE - 8);
        }
      }
    }
    ctx.strokeStyle = "rgba(232,195,106,0.45)";
    ctx.lineWidth = 12;
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    ctx.beginPath();
    WAYPOINTS.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
    ctx.stroke();
    ctx.strokeStyle = "rgba(62,224,255,0.28)";
    ctx.lineWidth = 3;
    ctx.stroke();

    const spawn = WAYPOINTS[0];
    const pulse = 16 + Math.sin(state.time * 4) * 3;
    ctx.fillStyle = "rgba(107,60,255,0.35)";
    ctx.beginPath(); ctx.arc(spawn.x, spawn.y, pulse + 8, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#6b3cff";
    ctx.beginPath(); ctx.arc(spawn.x, spawn.y, 16, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#3ee0ff";
    ctx.beginPath(); ctx.arc(spawn.x, spawn.y, 7, 0, Math.PI * 2); ctx.fill();

    const end = WAYPOINTS[WAYPOINTS.length - 1];
    ctx.fillStyle = "#5a4310";
    ctx.fillRect(end.x - 20, end.y - 18, 40, 36);
    ctx.fillStyle = "#8a6414";
    ctx.fillRect(end.x - 16, end.y - 24, 32, 38);
    ctx.fillStyle = "#e8c36a";
    ctx.fillRect(end.x - 18, end.y - 32, 10, 12);
    ctx.fillRect(end.x + 8, end.y - 32, 10, 12);
    ctx.fillStyle = "#3ee0ff";
    ctx.fillRect(end.x - 4, end.y - 8, 8, 16);
    ctx.fillStyle = "#e8c36a";
    ctx.font = "10px sans-serif";
    ctx.fillText("城关", end.x - 12, end.y + 28);
  }

  function drawTower(t) {
    const def = C.TOWERS[t.type];
    const st = towerStats(t);
    const p = tileCenter(t.c, t.r);
    if (state.selectedTowerId === t.id) {
      ctx.strokeStyle = "rgba(62,224,255,0.45)";
      ctx.beginPath(); ctx.arc(p.x, p.y, st.range, 0, Math.PI * 2); ctx.stroke();
    }
    ctx.fillStyle = "rgba(0,0,0,0.35)";
    ctx.beginPath(); ctx.ellipse(p.x, p.y + 14, 16, 6, 0, 0, Math.PI * 2); ctx.fill();
    if (t.type === "repeater") {
      ctx.fillStyle = "#6b4a22";
      ctx.fillRect(p.x - 12, p.y - 4, 24, 18);
      ctx.fillStyle = "#d4a017";
      ctx.fillRect(p.x - 10, p.y - 16, 20, 14);
      ctx.fillStyle = "#f0d48a";
      ctx.fillRect(p.x + 6, p.y - 12, 14, 3);
      ctx.fillRect(p.x + 6, p.y - 7, 14, 3);
    } else if (t.type === "arcane") {
      ctx.fillStyle = "#3a2a6a";
      ctx.fillRect(p.x - 10, p.y - 2, 20, 16);
      ctx.fillStyle = "#8b6cff";
      ctx.beginPath(); ctx.moveTo(p.x, p.y - 24); ctx.lineTo(p.x + 11, p.y + 2); ctx.lineTo(p.x - 11, p.y + 2); ctx.fill();
      ctx.fillStyle = "#d9ccff";
      ctx.beginPath(); ctx.arc(p.x, p.y - 10, 4, 0, Math.PI * 2); ctx.fill();
    } else if (t.type === "plasma") {
      ctx.fillStyle = "#1b3344";
      ctx.fillRect(p.x - 14, p.y - 8, 28, 20);
      ctx.fillStyle = "#3ee0ff";
      ctx.fillRect(p.x - 8, p.y - 16, 16, 10);
      ctx.fillStyle = "#e8ffff";
      ctx.fillRect(p.x + 8, p.y - 4, 14, 5);
    } else if (t.type === "frost") {
      ctx.fillStyle = "#245066";
      ctx.beginPath(); ctx.arc(p.x, p.y + 8, 12, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#7ad7ff";
      ctx.beginPath(); ctx.moveTo(p.x, p.y - 22); ctx.lineTo(p.x + 10, p.y + 2); ctx.lineTo(p.x, p.y + 10); ctx.lineTo(p.x - 10, p.y + 2); ctx.fill();
    } else {
      ctx.fillStyle = "#6a2e14";
      ctx.fillRect(p.x - 8, p.y - 16, 16, 30);
      ctx.fillStyle = "#ff7a3e";
      ctx.fillRect(p.x - 12, p.y - 8, 24, 6);
      ctx.fillStyle = "#ffcf70";
      ctx.beginPath(); ctx.arc(p.x, p.y - 20, 7 + Math.sin(state.time * 8) * 1.5, 0, Math.PI * 2); ctx.fill();
    }
    if (t.level > 1) {
      ctx.strokeStyle = t.level === 3 ? "#e8c36a" : "#9ad7ff";
      ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(p.x, p.y, 18, 0, Math.PI * 2); ctx.stroke();
    }
    if (t.flash) {
      ctx.fillStyle = "rgba(255,255,255,0.55)";
      ctx.beginPath(); ctx.arc(p.x, p.y, 18, 0, Math.PI * 2); ctx.fill();
    }
    ctx.fillStyle = "#e8c36a";
    ctx.font = "10px sans-serif";
    ctx.fillText("Lv" + t.level, p.x - 8, p.y + 26);
  }

  function drawEnemy(e) {
    const def = C.ENEMIES[e.type];
    ctx.save();
    ctx.translate(e.x, e.y);
    ctx.fillStyle = "rgba(0,0,0,0.3)";
    ctx.beginPath(); ctx.ellipse(0, def.radius - 2, def.radius, 4, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = e.hitFlash ? "#fff" : def.color;
    if (e.type === "mite") {
      ctx.beginPath(); ctx.ellipse(0, 0, def.radius + 2, def.radius - 2, 0, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = e.hitFlash ? "#fff" : "#9af0ff";
      ctx.beginPath(); ctx.moveTo(-8, 4); ctx.lineTo(-12, 10); ctx.moveTo(8, 4); ctx.lineTo(12, 10); ctx.stroke();
    } else if (e.type === "iron") {
      ctx.fillRect(-def.radius, -def.radius + 2, def.radius * 2, def.radius * 2 - 2);
      ctx.fillStyle = "#d5dbe6";
      ctx.fillRect(-6, -4, 12, 4);
    } else if (e.type === "orc") {
      ctx.beginPath(); ctx.arc(0, 1, def.radius, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = e.hitFlash ? "#fff" : "#2e7d32";
      ctx.fillRect(-def.radius - 2, -2, 5, 10);
      ctx.fillRect(def.radius - 3, -2, 5, 10);
    } else if (e.type === "mage") {
      ctx.beginPath(); ctx.moveTo(0, -def.radius - 4); ctx.lineTo(def.radius, def.radius); ctx.lineTo(-def.radius, def.radius); ctx.fill();
    } else if (def.boss) {
      ctx.beginPath(); ctx.arc(0, 0, def.radius, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#e8c36a";
      ctx.fillRect(-8, -def.radius - 6, 16, 6);
    } else {
      ctx.beginPath(); ctx.arc(0, 2, def.radius - 1, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#c0392b";
      ctx.fillRect(-7, -def.radius - 2, 14, 5);
    }
    ctx.fillStyle = "#0b1220";
    ctx.fillRect(-4, -3, 3, 3);
    ctx.fillRect(2, -3, 3, 3);
    if (def.boss) {
      ctx.strokeStyle = "#e8c36a";
      ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(0, 0, def.radius + 2, 0, Math.PI * 2); ctx.stroke();
      ctx.fillStyle = "#e8c36a";
      ctx.font = "11px sans-serif";
      ctx.fillText(def.name, -24, -def.radius - 10);
    }
    ctx.restore();
    const w = def.boss ? 44 : 24;
    ctx.fillStyle = "#1a1020";
    ctx.fillRect(e.x - w / 2, e.y - def.radius - 8, w, 4);
    ctx.fillStyle = e.hp / e.maxHp > 0.4 ? "#3dcc8a" : "#ff5a6a";
    ctx.fillRect(e.x - w / 2, e.y - def.radius - 8, w * clamp(e.hp / e.maxHp, 0, 1), 4);
    if (e.slow > 0) {
      ctx.strokeStyle = "rgba(122,215,255,0.8)";
      ctx.beginPath(); ctx.arc(e.x, e.y, def.radius + 3, 0, Math.PI * 2); ctx.stroke();
    }
  }

  function drawHero(hero) {
    const def = C.HEROES[hero.id];
    if (hero.dead) {
      ctx.globalAlpha = 0.45;
    }
    ctx.fillStyle = "rgba(0,0,0,0.35)";
    ctx.beginPath(); ctx.ellipse(hero.x, hero.y + 14, 12, 5, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = def.color;
    ctx.beginPath(); ctx.arc(hero.x, hero.y - 2, 11, 0, Math.PI * 2); ctx.fill();
    ctx.fillRect(hero.x - 8, hero.y + 4, 16, 12);
    ctx.fillStyle = "#f3d2b0";
    ctx.beginPath(); ctx.arc(hero.x, hero.y - 8, 6, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#0b1220";
    ctx.fillRect(hero.x - 4, hero.y - 9, 2, 2);
    ctx.fillRect(hero.x + 2, hero.y - 9, 2, 2);
    ctx.strokeStyle = hero.id === "guanyu" ? "#e8c36a" : hero.id === "jaina" ? "#d9f6ff" : "#fff1b8";
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(hero.x + hero.facing * 8, hero.y + 4);
    ctx.lineTo(hero.x + hero.facing * 24, hero.y - 12);
    ctx.stroke();
    if (hero.id === "guanyu") {
      ctx.fillStyle = "#1f7a4d";
      ctx.fillRect(hero.x - 3, hero.y - 2, 6, 8);
    }
    if (hero.attackFlash) {
      ctx.strokeStyle = "#fff";
      ctx.beginPath(); ctx.arc(hero.x, hero.y, 20, 0, Math.PI * 2); ctx.stroke();
    }
    ctx.fillStyle = "#eef3ff";
    ctx.font = "11px sans-serif";
    ctx.fillText(def.name, hero.x - 28, hero.y - 20);
    ctx.globalAlpha = 1;
  }

  function drawShots() {
    for (const s of state.shots) {
      if (s.kind === "beam") {
        ctx.strokeStyle = s.color;
        ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(s.x, s.y); ctx.lineTo(s.tx, s.ty); ctx.stroke();
      } else if (s.kind === "rocket") {
        ctx.strokeStyle = "#ffb347";
        ctx.lineWidth = 6;
        ctx.beginPath();
        ctx.moveTo(s.x, s.y);
        ctx.lineTo(s.x + Math.cos(s.ang) * 340, s.y + Math.sin(s.ang) * 340);
        ctx.stroke();
      } else {
        ctx.fillStyle = s.color;
        ctx.beginPath(); ctx.arc(s.x, s.y, s.kind === "arrow" ? 3 : 5, 0, Math.PI * 2); ctx.fill();
      }
    }
  }

  function drawFields() {
    for (const f of state.fields) {
      ctx.fillStyle = f.color;
      ctx.beginPath(); ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2); ctx.fill();
    }
  }
  function drawParticles() {
    for (const p of state.particles) {
      ctx.globalAlpha = clamp(p.life / p.max, 0, 1);
      ctx.fillStyle = p.color;
      ctx.fillRect(p.x, p.y, p.size, p.size);
    }
    ctx.globalAlpha = 1;
  }
  function drawFloats() {
    ctx.font = "bold 13px sans-serif";
    for (const f of state.floats) {
      ctx.globalAlpha = clamp(f.life / 0.9, 0, 1);
      ctx.fillStyle = f.color;
      ctx.fillText(f.text, f.x, f.y);
    }
    ctx.globalAlpha = 1;
  }
  function drawHover() {
    if (!state.hover || state.mode !== "play" || !state.selectedTowerType) return;
    const { c, r } = state.hover;
    const ok = canPlace(c, r) && state.gold >= C.TOWERS[state.selectedTowerType].cost;
    ctx.strokeStyle = ok ? "rgba(61,204,138,0.9)" : "rgba(255,90,106,0.8)";
    ctx.lineWidth = 2;
    ctx.strokeRect(c * C.TILE + 2, r * C.TILE + 2, C.TILE - 4, C.TILE - 4);
    if (ok) {
      const stRange = C.TOWERS[state.selectedTowerType].range;
      const p = tileCenter(c, r);
      ctx.strokeStyle = "rgba(62,224,255,0.25)";
      ctx.beginPath(); ctx.arc(p.x, p.y, stRange, 0, Math.PI * 2); ctx.stroke();
    }
  }

  function canvasPos(ev) {
    if (!view) return { x: 0, y: 0, c: -1, r: -1 };
    return view.pick(ev.clientX, ev.clientY) || { x: 0, y: 0, c: -1, r: -1 };
  }

  function onCanvasClick(ev) {
    if (state.mode !== "play" || state.paused) return;
    SFX.ensure();
    const p = canvasPos(ev);
    const tower = state.towers.find((t) => t.c === p.c && t.r === p.r);
    if (tower) {
      state.selectedTowerId = tower.id;
      syncHud();
      return;
    }
    if (state.selectedTowerType && canPlace(p.c, p.r) && state.gold >= C.TOWERS[state.selectedTowerType].cost) {
      placeTower(state.selectedTowerType, p.c, p.r);
      return;
    }
    if (state.hero && !state.hero.dead) {
      state.hero.tx = clamp(p.x, 10, W - 10);
      state.hero.ty = clamp(p.y, 10, H - 10);
      state.selectedTowerId = null;
      syncHud();
    }
  }

  function onCanvasRightClick(ev) {
    ev.preventDefault();
    if (state.mode !== "play" || state.paused || !state.hero || state.hero.dead) return;
    const p = canvasPos(ev);
    state.selectedTowerType = null;
    state.hero.tx = clamp(p.x, 10, W - 10);
    state.hero.ty = clamp(p.y, 10, H - 10);
    syncHud();
  }

  function syncHud() {
    ui.gold.textContent = String(state.gold);
    ui.lives.textContent = String(Math.max(0, state.lives));
    ui.wave.textContent = state.wave + " / " + C.WAVES.length;
    ui.diffLabel.textContent = diff().name;
    ui.combo.textContent = String(state.combo);
    ui.pop.textContent = state.towers.length + " / " + state.popMax;
    ui.btnWave.disabled = state.mode !== "play" || state.waveActive || state.challengeActive || state.wave >= C.WAVES.length;
    ui.btnWave.textContent = state.waveActive || state.challengeActive ? "敌军来袭" : state.wave === 0 ? "开始波次" : "下一波";
    ui.btnChallenge.disabled = state.mode !== "play" || state.waveActive || state.challengeActive || state.wave < 1 || state.wave >= C.WAVES.length;
    ui.btnSpeed.textContent = state.speed + "×";
    ui.btnPause.textContent = state.paused ? "继续" : "暂停";
    const hero = state.hero;
    if (hero) {
      const def = C.HEROES[hero.id];
      ui.heroName.textContent = def.name;
      ui.heroTitle.textContent = hero.dead ? "重返中…" : def.title;
      ui.heroPortrait.style.background = "radial-gradient(circle at 30% 30%, " + def.color + ", #121826)";
      ui.heroHp.style.width = (hero.maxHp ? (hero.hp / hero.maxHp) * 100 : 0) + "%";
      ui.heroHpText.textContent = Math.ceil(hero.hp) + " / " + hero.maxHp;
      ui.heroXp.style.width = (hero.xp / xpNeed(hero.level)) * 100 + "%";
      ui.heroXpText.textContent = "Lv." + hero.level;
      ui.qName.textContent = def.q.name;
      ui.wName.textContent = def.w.name;
      ui.qCd.textContent = hero.q > 0 ? hero.q.toFixed(1) : "";
      ui.wCd.textContent = hero.w > 0 ? hero.w.toFixed(1) : "";
    }
    [...ui.towerCards.children].forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.type === state.selectedTowerType);
      const def = C.TOWERS[btn.dataset.type];
      btn.disabled = state.gold < def.cost || state.towers.length >= state.popMax;
    });
    [...ui.gearShop.children].forEach((btn) => {
      const item = C.ITEMS[btn.dataset.item];
      const owned = !!state.items[btn.dataset.item];
      btn.classList.toggle("owned", owned);
      btn.disabled = state.mode !== "play" || owned || state.gold < item.cost;
    });
    const selected = state.towers.find((t) => t.id === state.selectedTowerId);
    if (selected) {
      const def = C.TOWERS[selected.type];
      const st = towerStats(selected);
      ui.inspect.classList.remove("hidden");
      ui.inspectName.textContent = def.name + "  Lv." + selected.level + (selected.hold ? " · 停手" : "");
      ui.inspectDesc.textContent = "战功 " + (selected.merit || 0) + " · " + (selected.level >= TOWER_MAX ? "已满级 · 出售 +" + st.sellValue : "升级 " + st.upgradeCost + " 金 · 出售 +" + st.sellValue);
      ui.btnUpgrade.disabled = selected.level >= TOWER_MAX || state.gold < st.upgradeCost;
      ui.btnHold.textContent = selected.hold ? "开火" : "停手";
      ui.btnHold.disabled = false;
      ui.btnSell.disabled = false;
    } else {
      ui.inspect.classList.add("hidden");
    }
  }

  function buildShop() {
    ui.towerCards.innerHTML = "";
    Object.values(C.TOWERS).forEach((def, i) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "tower-card";
      btn.dataset.type = def.id;
      btn.innerHTML = "<strong>" + def.name + "</strong><small>" + def.era + " · " + def.desc + "</small><span class='cost'>" + def.cost + " 金 · " + (i + 1) + "</span>";
      btn.addEventListener("click", () => {
        state.selectedTowerType = state.selectedTowerType === def.id ? null : def.id;
        state.selectedTowerId = null;
        syncHud();
      });
      ui.towerCards.appendChild(btn);
    });
    ui.diffCards.innerHTML = "";
    Object.values(C.DIFFICULTIES).forEach((d) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "hero-card diff-card " + d.id;
      btn.dataset.diff = d.id;
      btn.innerHTML = "<div class='tag'>" + d.tag + "</div><h3>" + d.name + "</h3><p>" + d.desc + "</p><p>开局 " + d.gold + " 金 · 城防 " + d.lives + "</p>";
      btn.addEventListener("click", () => {
        state.difficulty = d.id;
        ui.overlayDiff.classList.add("hidden");
        ui.overlayHero.classList.remove("hidden");
        state.mode = "hero";
        syncHud();
      });
      ui.diffCards.appendChild(btn);
    });
    ui.gearShop.innerHTML = "";
    Object.values(C.ITEMS).forEach((item) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.dataset.item = item.id;
      btn.innerHTML = "<strong>" + item.name + "</strong><small>" + item.desc + " · " + item.cost + " 金</small>";
      btn.addEventListener("click", () => buyItem(item.id));
      ui.gearShop.appendChild(btn);
    });
    ui.heroCards.innerHTML = "";
    Object.values(C.HEROES).forEach((h) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "hero-card";
      btn.innerHTML = "<div class='tag'>" + h.tag + "</div><h3>" + h.name + "</h3><p>" + h.desc + "</p><p>Q " + h.q.name + " · W " + h.w.name + "</p>";
      btn.addEventListener("click", () => {
        SFX.ensure();
        resetGame(h.id);
      });
      ui.heroCards.appendChild(btn);
    });
  }

  document.getElementById("btn-start").addEventListener("click", () => {
    SFX.ensure();
    ui.overlayTitle.classList.add("hidden");
    ui.overlayDiff.classList.remove("hidden");
    state.mode = "diff";
  });
  document.getElementById("btn-restart").addEventListener("click", () => {
    ui.overlayResult.classList.add("hidden");
    ui.overlayDiff.classList.remove("hidden");
    state.mode = "diff";
  });
  ui.btnWave.addEventListener("click", startWave);
  ui.btnChallenge.addEventListener("click", startChallenge);
  const SPEEDS = [1, 2, 3, 5, 10, 20, 50, 100];
  ui.btnSpeed.addEventListener("click", () => {
    const i = SPEEDS.indexOf(state.speed);
    state.speed = SPEEDS[(i + 1) % SPEEDS.length];
    syncHud();
  });
  function togglePause() {
    if (state.mode !== "play") return;
    state.paused = !state.paused;
    ui.overlayPause.classList.toggle("hidden", !state.paused);
    syncHud();
  }
  ui.btnPause.addEventListener("click", togglePause);
  document.getElementById("btn-resume").addEventListener("click", togglePause);
  ui.btnMute.addEventListener("click", () => {
    ui.btnMute.textContent = SFX.toggle() ? "×" : "♪";
  });
  ui.btnQ.addEventListener("click", () => castAbility("q"));
  ui.btnW.addEventListener("click", () => castAbility("w"));
  ui.btnUpgrade.addEventListener("click", () => {
    const t = state.towers.find((x) => x.id === state.selectedTowerId);
    if (!t || t.level >= TOWER_MAX) return;
    const st = towerStats(t);
    if (state.gold < st.upgradeCost) return;
    state.gold -= st.upgradeCost;
    t.spent += st.upgradeCost;
    t.level += 1;
    SFX.upgrade();
    burst(t.c * C.TILE + 24, t.r * C.TILE + 24, "#e8c36a", 14, 90);
    showToast(C.TOWERS[t.type].name + " 升至 " + t.level + " 级");
    syncHud();
  });
  ui.btnHold.addEventListener("click", () => {
    const t = state.towers.find((x) => x.id === state.selectedTowerId);
    toggleHold(t);
  });
  ui.btnSell.addEventListener("click", () => {
    const idx = state.towers.findIndex((x) => x.id === state.selectedTowerId);
    if (idx < 0) return;
    const t = state.towers[idx];
    const st = towerStats(t);
    state.gold += st.sellValue;
    state.towers.splice(idx, 1);
    state.selectedTowerId = null;
    SFX.place();
    syncHud();
  });
    canvas.addEventListener("click", onCanvasClick);
    canvas.addEventListener("contextmenu", onCanvasRightClick);
  canvas.addEventListener("mousemove", (ev) => {
    const p = canvasPos(ev);
    state.hover = { c: p.c, r: p.r };
  });
  window.addEventListener("keydown", (ev) => {
    if (ev.key === " " || ev.key === "Enter") {
      if (state.mode === "play" && !state.waveActive) { ev.preventDefault(); startWave(); }
    }
    if (ev.key === "Escape" && state.selectedTowerType) {
      state.selectedTowerType = null;
      syncHud();
      return;
    }
    if (ev.key === "p" || ev.key === "P" || ev.key === "Escape") togglePause();
    if (ev.key === "q" || ev.key === "Q") castAbility("q");
    if (ev.key === "w" || ev.key === "W") castAbility("w");
    if (ev.key === "s" || ev.key === "S") {
      const t = state.towers.find((x) => x.id === state.selectedTowerId);
      toggleHold(t);
    }
    if (ev.key === "l" || ev.key === "L") {
      const t = state.towers.find((x) => x.id === state.selectedTowerId);
      if (t) showToast(C.TOWERS[t.type].name + " 战功 " + (t.merit || 0) + " · " + t.level + " 级");
      else showToast(activeSets().map((s) => s.name).join(" · ") || "尚未组成阵法");
    }
    if (ev.key >= "1" && ev.key <= "5") {
      const ids = Object.keys(C.TOWERS);
      state.selectedTowerType = ids[Number(ev.key) - 1];
      syncHud();
    }
  });

  let last = performance.now();
  const SIM_STEP = 1 / 40;
  function loop(now) {
    const raw = Math.min(0.1, (now - last) / 1000);
    last = now;
    let remain = raw * state.speed;
    while (remain > 0) {
      const dt = Math.min(SIM_STEP, remain);
      update(dt);
      remain -= dt;
      if (state.mode !== "play" || state.paused) break;
    }
    draw();
    requestAnimationFrame(loop);
  }

  buildShop();
  syncHud();
  createView(canvas, C, C.PATH).then((ready) => {
    view = ready;
    const loading = document.getElementById("loading");
    if (loading) loading.remove();
    requestAnimationFrame(loop);
  }).catch((err) => {
    const loading = document.getElementById("loading");
    if (loading) loading.textContent = "战场加载失败";
    console.error(err);
  });

  window.TD = {
    getState() {
      return {
        mode: state.mode,
        gold: state.gold,
        lives: state.lives,
        wave: state.wave,
        waves: C.WAVES.length,
        difficulty: state.difficulty,
        waveActive: state.waveActive,
        towers: state.towers.length,
        enemies: state.enemies.length,
        queued: state.spawnQueue.length,
        kills: state.kills,
        pop: state.towers.length,
        popMax: state.popMax,
        challengeActive: state.challengeActive,
        items: { ...state.items },
        sets: activeSets().map((s) => s.id),
        speed: state.speed,
        time: state.time,
        hero: state.hero && { id: state.hero.id, hp: state.hero.hp, level: state.hero.level, x: state.hero.x, y: state.hero.y, q: state.hero.q, w: state.hero.w },
        paused: state.paused,
      };
    },
    start() {
      ui.overlayTitle.classList.add("hidden");
      ui.overlayDiff.classList.remove("hidden");
      state.mode = "diff";
    },
    pickDifficulty(id) {
      if (!C.DIFFICULTIES[id]) return false;
      state.difficulty = id;
      ui.overlayDiff.classList.add("hidden");
      ui.overlayHero.classList.remove("hidden");
      state.mode = "hero";
      syncHud();
      return true;
    },
    pickHero(id) { resetGame(id); },
    placeTower,
    startWave,
    startChallenge,
    buyItem,
    toggleHoldSelected() {
      const t = state.towers.find((x) => x.id === state.selectedTowerId);
      return toggleHold(t);
    },
    sellSelected() { ui.btnSell.click(); },
    castAbility,
    moveHero(x, y) { if (state.hero) { state.hero.tx = x; state.hero.ty = y; } },
    setSpeed(n) { state.speed = n; syncHud(); },
    canPlace,
    tileCenter,
    upgradeSelected() { ui.btnUpgrade.click(); },
    selectTowerAt(c, r) {
      const t = state.towers.find((x) => x.c === c && x.r === r);
      if (t) { state.selectedTowerId = t.id; syncHud(); return true; }
      return false;
    },
    pickAt(clientX, clientY) { return view ? view.pick(clientX, clientY) : null; },
  };
