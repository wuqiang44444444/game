(function (global) {
  const TILE = 48;
  const COLS = 20;
  const ROWS = 10;
  const PATH = [
    [0, 1], [1, 1], [2, 1], [3, 1], [4, 1],
    [4, 2], [4, 3], [4, 4], [4, 5], [4, 6],
    [5, 6], [6, 6], [7, 6], [8, 6], [9, 6],
    [9, 5], [9, 4], [9, 3], [9, 2],
    [10, 2], [11, 2], [12, 2], [13, 2],
    [13, 3], [13, 4], [13, 5], [13, 6], [13, 7],
    [14, 7], [15, 7], [16, 7], [17, 7], [18, 7], [19, 7],
  ];

  const TOWERS = {
    repeater: {
      id: "repeater",
      name: "诸葛连弩",
      era: "三国",
      desc: "快速点射，优先打击最前方敌军。",
      cost: 50,
      color: "#d4a017",
      range: 118,
      damage: 9,
      rate: 0.38,
      splash: 0,
      slow: 0,
      buff: 0,
      projectile: "arrow",
    },
    arcane: {
      id: "arcane",
      name: "奥术尖塔",
      era: "魔兽",
      desc: "奥术弹溅射，克制成群杂兵。",
      cost: 80,
      color: "#8b6cff",
      range: 124,
      damage: 16,
      rate: 0.85,
      splash: 46,
      slow: 0,
      buff: 0,
      projectile: "orb",
    },
    plasma: {
      id: "plasma",
      name: "等离子炮",
      era: "星海",
      desc: "高伤光束，适合点杀重甲。",
      cost: 120,
      color: "#3ee0ff",
      range: 150,
      damage: 34,
      rate: 1.15,
      splash: 0,
      slow: 0,
      buff: 0,
      projectile: "beam",
    },
    frost: {
      id: "frost",
      name: "寒霜图腾",
      era: "魔兽",
      desc: "减速光环，附带轻微冰伤。",
      cost: 70,
      color: "#7ad7ff",
      range: 108,
      damage: 4,
      rate: 0.7,
      splash: 108,
      slow: 0.38,
      buff: 0,
      projectile: "frost",
    },
    beacon: {
      id: "beacon",
      name: "烽火台",
      era: "三国",
      desc: "鼓舞附近防御塔，提升攻速。",
      cost: 90,
      color: "#ff7a3e",
      range: 130,
      damage: 0,
      rate: 1,
      splash: 0,
      slow: 0,
      buff: 0.22,
      projectile: "none",
    },
  };

  const HEROES = {
    guanyu: {
      id: "guanyu",
      name: "关羽·星刃",
      title: "裂空武圣",
      tag: "近战 · 三国 × 星海",
      desc: "青龙偃月裹着相位刃。贴身清场，冲锋切开阵线。",
      color: "#3dcc8a",
      hp: 420,
      speed: 92,
      range: 42,
      damage: 28,
      rate: 0.55,
      q: { name: "青龙旋斩", cd: 6 },
      w: { name: "裂空冲锋", cd: 9 },
    },
    jaina: {
      id: "jaina",
      name: "吉安娜·相位",
      title: "霜火执政官",
      tag: "法师 · 魔兽 × 星海",
      desc: "寒冰与相位火箭齐射。控场减速，再以暴风雪收割。",
      color: "#7ad7ff",
      hp: 280,
      speed: 80,
      range: 130,
      damage: 22,
      rate: 0.7,
      q: { name: "霜冻新星", cd: 7 },
      w: { name: "相位暴雪", cd: 11 },
    },
    zhuge: {
      id: "zhuge",
      name: "诸葛亮·量子",
      title: "卧龙星盘",
      tag: "军师 · 三国 × 魔兽",
      desc: "八阵图锁住路径，东风火箭贯穿长廊。",
      color: "#e8c36a",
      hp: 300,
      speed: 78,
      range: 140,
      damage: 18,
      rate: 0.75,
      q: { name: "八阵困敌", cd: 8 },
      w: { name: "东风火箭", cd: 10 },
    },
  };

  const ENEMIES = {
    yellow: { id: "yellow", name: "黄巾残兵", hp: 36, speed: 46, gold: 7, xp: 6, radius: 11, color: "#d6b23a", leak: 1 },
    orc: { id: "orc", name: "兽人步兵", hp: 92, speed: 34, gold: 11, xp: 10, radius: 13, color: "#4caf50", leak: 1 },
    mite: { id: "mite", name: "裂隙虫", hp: 24, speed: 78, gold: 6, xp: 5, radius: 9, color: "#3ee0ff", leak: 1 },
    iron: { id: "iron", name: "铁甲傀儡", hp: 170, speed: 28, gold: 16, xp: 14, radius: 14, color: "#9aa3b5", leak: 2, armor: 0.35 },
    mage: { id: "mage", name: "相位术士", hp: 80, speed: 40, gold: 14, xp: 12, radius: 12, color: "#b388ff", leak: 1, slowResist: 0.7 },
    beast: { id: "beast", name: "攻城巨兽", hp: 980, speed: 24, gold: 80, xp: 60, radius: 22, color: "#c45c26", leak: 5, boss: true },
    dong: { id: "dong", name: "虚空董卓", hp: 1680, speed: 22, gold: 140, xp: 90, radius: 24, color: "#ff5a6a", leak: 8, boss: true, armor: 0.2 },
  };

  const OPENING_WAVES = [
    [{ type: "yellow", count: 14, gap: 0.7 }],
    [{ type: "yellow", count: 16, gap: 0.55 }, { type: "mite", count: 8, gap: 0.4 }],
    [{ type: "orc", count: 11, gap: 0.75 }, { type: "yellow", count: 11, gap: 0.5 }],
    [{ type: "mite", count: 22, gap: 0.32 }, { type: "orc", count: 8, gap: 0.7 }],
    [{ type: "iron", count: 11, gap: 0.85 }, { type: "yellow", count: 14, gap: 0.45 }],
    [{ type: "beast", count: 1, gap: 1 }, { type: "orc", count: 11, gap: 0.55 }, { type: "mite", count: 11, gap: 0.35 }],
    [{ type: "mage", count: 11, gap: 0.6 }, { type: "iron", count: 8, gap: 0.8 }],
    [{ type: "mite", count: 24, gap: 0.28 }, { type: "mage", count: 11, gap: 0.5 }, { type: "orc", count: 11, gap: 0.6 }],
    [{ type: "iron", count: 14, gap: 0.7 }, { type: "mage", count: 11, gap: 0.5 }, { type: "beast", count: 1, gap: 1 }],
    [{ type: "dong", count: 1, gap: 1 }, { type: "iron", count: 11, gap: 0.65 }, { type: "mite", count: 18, gap: 0.3 }, { type: "mage", count: 8, gap: 0.5 }],
  ];

  function grow(base, wave) {
    return Math.max(1, Math.round(base * (1 + (wave - 1) * 0.026)));
  }

  function laterWave(wave) {
    const slot = ((wave - 1) % 10) + 1;
    const gap = Math.max(0.22, 0.62 - wave * 0.0034);
    if (slot === 1) return [{ type: "yellow", count: grow(16, wave), gap }, { type: "mite", count: grow(10, wave), gap: gap * 0.7 }];
    if (slot === 2) return [{ type: "orc", count: grow(12, wave), gap: gap + 0.08 }, { type: "yellow", count: grow(12, wave), gap }];
    if (slot === 3) return [{ type: "mite", count: grow(22, wave), gap: gap * 0.55 }, { type: "orc", count: grow(10, wave), gap }];
    if (slot === 4) return [{ type: "iron", count: grow(12, wave), gap: gap + 0.12 }, { type: "yellow", count: grow(14, wave), gap }];
    if (slot === 5) return [{ type: "beast", count: 1 + Math.floor(wave / 50), gap: 1.1 }, { type: "orc", count: grow(12, wave), gap }, { type: "mite", count: grow(12, wave), gap: gap * 0.65 }];
    if (slot === 6) return [{ type: "mage", count: grow(12, wave), gap }, { type: "iron", count: grow(10, wave), gap: gap + 0.1 }];
    if (slot === 7) return [{ type: "mite", count: grow(24, wave), gap: gap * 0.52 }, { type: "mage", count: grow(12, wave), gap }, { type: "orc", count: grow(12, wave), gap }];
    if (slot === 8) return [{ type: "iron", count: grow(14, wave), gap: gap + 0.08 }, { type: "mage", count: grow(12, wave), gap }];
    if (slot === 9) return [{ type: "iron", count: grow(14, wave), gap }, { type: "mage", count: grow(12, wave), gap }, { type: "beast", count: 1, gap: 1 }];
    return [
      { type: "dong", count: 1 + Math.floor(wave / 50), gap: 1.15 },
      { type: "iron", count: grow(12, wave), gap },
      { type: "mite", count: grow(18, wave), gap: gap * 0.55 },
      { type: "mage", count: grow(10, wave), gap },
    ];
  }

  const WAVES = OPENING_WAVES.concat(Array.from({ length: 90 }, (_, i) => laterWave(i + 11)));

  const DIFFICULTIES = {
    easy: {
      id: "easy",
      name: "简单",
      tag: "宽裕布阵",
      desc: "敌军更少、更脆，开局金币和城防都更宽裕。适合先熟悉路线和塔位。",
      gold: 420,
      lives: 30,
      hp: 0.58,
      speed: 0.86,
      count: 0.72,
      goldMul: 1.28,
      hpScale: 0.042,
    },
    medium: {
      id: "medium",
      name: "中等",
      tag: "标准战役",
      desc: "标准数量和强度。需要像样的塔阵和英雄走位，但容错还在。",
      gold: 300,
      lives: 20,
      hp: 1,
      speed: 1,
      count: 1,
      goldMul: 1,
      hpScale: 0.068,
    },
    hard: {
      id: "hard",
      name: "难",
      tag: "全力死守",
      desc: "开局更紧，敌军更多、更快、更硬。漏怪代价高，只有满阵升级并持续指挥英雄才守得住。",
      gold: 220,
      lives: 12,
      hp: 1.78,
      speed: 1.24,
      count: 1.45,
      goldMul: 0.7,
      hpScale: 0.108,
    },
  };

  const ITEMS = {
    blade: { id: "blade", name: "青龙佩", cost: 90, desc: "英雄伤害提高 18%。" },
    armor: { id: "armor", name: "玄甲", cost: 80, desc: "英雄生命上限提高 80。" },
    seal: { id: "seal", name: "星盘印", cost: 110, desc: "英雄技能冷却缩短 15%。" },
  };

  const SETS = [
    { id: "three", name: "三国连营", need: ["repeater", "beacon"], mul: 1.08, desc: "连弩与烽火台同在，塔伤 +8%。" },
    { id: "rift", name: "裂隙双仪", need: ["arcane", "frost"], mul: 1.08, desc: "奥术与寒霜同在，塔伤 +8%。" },
    { id: "star", name: "星海阵列", need: ["plasma"], mul: 1.05, desc: "等离子炮入阵，塔伤 +5%。" },
    { id: "full", name: "五方齐备", need: ["repeater", "arcane", "plasma", "frost", "beacon"], mul: 1.12, desc: "五类塔齐备，塔伤再 +12%。" },
  ];

  const MERIT_STARS = [10, 24, 44, 70];

  global.TD_CONFIG = { TILE, COLS, ROWS, PATH, TOWERS, HEROES, ENEMIES, WAVES, DIFFICULTIES, ITEMS, SETS, MERIT_STARS };
})(window);
