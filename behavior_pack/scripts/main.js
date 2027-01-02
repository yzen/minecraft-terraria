// Terraria Mobs — gameplay script.
// Stable @minecraft/server 2.0.0 API (Minecraft 1.26.x). No experimental toggles.
//
// v1.3.0 design:
//  - Flyer movement, targeting, and contact damage are script-driven with block collision checks,
//    so flyers chase on sight and never pass through walls.
//  - Antlion is stationary; the script fires its sand balls and applies contact damage.
//  - Hornet, King Slime minions, and Eye of Cthulhu minions are script-driven.
//  - Stinger Bow fires Stinger Arrows (first) or Poison Darts (fallback) through the script.
//  - Slime Staff friendly slimes, Depth Meter, Royal Gel, Binoculars, Shield, Poison Dart, Asphalt.
//  - Every subsystem runs in its own guarded interval and every subscription is guarded, so
//    one failure cannot stop the other features.

import { world, system, InputButton, ButtonState, EquipmentSlot } from "@minecraft/server";

const VERSION = "1.4.0";

const IDS = {
  suspiciousEye: "terraria:suspicious_looking_eye",
  slimeCrown: "terraria:slime_crown",
  slimeStaff: "terraria:slime_staff",
  depthMeter: "terraria:depth_meter",
  royalGel: "terraria:royal_gel",
  binoculars: "terraria:binoculars",
  shield: "terraria:shield_of_cthulhu",
  poisonDart: "terraria:poison_dart",
  stingerArrow: "terraria:stinger_arrow",
  stingerBow: "terraria:stinger_bow",
  friendlySlime: "terraria:friendly_slime",
  blueSlime: "terraria:blue_slime",
  kingSlime: "terraria:king_slime",
  eyeOfCthulhu: "terraria:eye_of_cthulhu",
  servant: "terraria:servant_of_cthulhu",
  demonEye: "terraria:demon_eye",
  caveBat: "terraria:cave_bat",
  eaterOfSouls: "terraria:eater_of_souls",
  crimera: "terraria:crimera",
  hornet: "terraria:hornet",
  antlion: "terraria:antlion",
  stingerProjectile: "terraria:stinger_projectile",
  sandBallProjectile: "terraria:sand_ball_projectile",
  stingerArrowProjectile: "terraria:stinger_arrow_projectile",
  poisonDartProjectile: "terraria:poison_dart_projectile",
  asphalt: "terraria:asphalt",
};

const DIMENSIONS = ["overworld", "nether", "the_end"];
const SEA_LEVEL = 63;
const MAX_FRIENDLY_SLIMES = 4;
const USE_GUARD_TICKS = 10;

const SUMMON_ITEMS = {
  [IDS.suspiciousEye]: { entity: IDS.eyeOfCthulhu, forward: 6, yOffset: 3, sound: "mob.wither.spawn" },
  [IDS.slimeCrown]: { entity: IDS.kingSlime, forward: 8, yOffset: 1, sound: "mob.wither.spawn" },
};

const BOSS_MINIONS = [
  { bossType: IDS.kingSlime, minionType: IDS.blueSlime, radius: 16, cap: 6, count: 2, interval: 200, sound: "mob.slime.big", pitch: 0.9, yOffset: 0.5 },
  { bossType: IDS.eyeOfCthulhu, minionType: IDS.servant, radius: 14, cap: 6, count: 2, interval: 220, sound: "mob.phantom.swoop", pitch: 0.8, yOffset: 0.8 },
];

// Flyers controlled by the script. step = blocks per 2 ticks.
const FLYERS = [
  { type: IDS.demonEye, radius: 20, step: 0.34, reach: 1.4, damage: 4, aim: 1.0, width: 0.6, height: 0.7, cooldown: 20 },
  { type: IDS.caveBat, radius: 16, step: 0.36, reach: 1.2, damage: 2, aim: 1.0, width: 0.5, height: 0.5, cooldown: 20 },
  { type: IDS.eaterOfSouls, radius: 20, step: 0.22, reach: 1.5, damage: 4, aim: 1.0, width: 0.6, height: 0.9, cooldown: 20 },
  { type: IDS.crimera, radius: 20, step: 0.22, reach: 1.5, damage: 4, aim: 1.0, width: 0.6, height: 0.9, cooldown: 20 },
  { type: IDS.hornet, radius: 24, step: 0.32, reach: 1.5, damage: 4, aim: 1.0, width: 0.7, height: 0.8, cooldown: 20 },
  { type: IDS.servant, radius: 24, step: 0.36, reach: 1.1, damage: 2, aim: 0.8, width: 0.45, height: 0.5, cooldown: 20 },
  { type: IDS.eyeOfCthulhu, radius: 40, step: 0.26, reach: 2.4, damage: 5, phaseTwoDamage: 7, aim: 1.4, width: 1.6, height: 1.9, cooldown: 20, ignoreBlocks: true },
];

// Eye of Cthulhu flees at dawn (about 6:00-7:00 AM: time 0..1000).
const MORNING_START = 0;
const MORNING_END = 1000;
const MORNING_DESPAWN = [IDS.eyeOfCthulhu, IDS.servant];

const SHOOTERS = [
  { type: IDS.hornet, projectile: IDS.stingerProjectile, minRange: 2.0, maxRange: 14.0, cooldownMin: 30, cooldownMax: 50, speed: 1.8, aimHeight: 1.1, yOffset: 0.5, forward: 1.0, lift: 0.02, contactDamage: 0 },
  { type: IDS.antlion, projectile: IDS.sandBallProjectile, minRange: 2.0, maxRange: 10.0, cooldownMin: 40, cooldownMax: 70, speed: 1.15, aimHeight: 0.9, yOffset: 0.7, forward: 0.9, lift: 0.08, contactDamage: 2, contactRange: 1.4, faceTarget: true },
];

const PASSABLE_BLOCKS = new Set([
  "minecraft:air",
  "minecraft:short_grass",
  "minecraft:tall_grass",
  "minecraft:fern",
  "minecraft:large_fern",
  "minecraft:dandelion",
  "minecraft:poppy",
  "minecraft:vine",
  "minecraft:snow_layer",
  "minecraft:seagrass",
  "minecraft:kelp",
  "minecraft:deadbush",
  "minecraft:torch",
]);

// Per-player / per-entity state.
const warnedKeys = new Set();
const lastSummonTick = new Map();
const lastStaffTick = new Map();
const lastDartTick = new Map();
const lastBowTick = new Map();
const lastShieldTap = new Map();
const nextDashTick = new Map();
const dashState = new Map(); // player id -> { until, dir, hit }
const zoomed = new Set(); // player ids currently zoomed with Binoculars
const nextMinionTick = new Map(); // boss id + minion type -> tick
const nextShotTick = new Map(); // shooter entity id -> tick
const nextContactTick = new Map(); // attacker entity id -> tick

// ---------------------------------------------------------------------------
// Logging and small helpers
// ---------------------------------------------------------------------------

function warnOnce(key, error) {
  if (warnedKeys.has(key)) {
    return;
  }
  warnedKeys.add(key);
  const text = error && error.stack ? error.stack : String(error);
  console.warn("[terraria_mobs] " + key + ": " + text);
}

function getContainer(player) {
  try {
    const inv = player.getComponent("minecraft:inventory");
    return inv ? inv.container : undefined;
  } catch (error) {
    return undefined;
  }
}

function hasItem(player, typeId) {
  const container = getContainer(player);
  if (!container) {
    return false;
  }
  for (let slot = 0; slot < container.size; slot++) {
    const item = container.getItem(slot);
    if (item && item.typeId === typeId) {
      return true;
    }
  }
  return false;
}

function consumeItemById(player, typeId) {
  const container = getContainer(player);
  if (!container) {
    return false;
  }
  for (let slot = 0; slot < container.size; slot++) {
    const item = container.getItem(slot);
    if (item && item.typeId === typeId) {
      if (item.amount > 1) {
        item.amount -= 1;
        container.setItem(slot, item);
      } else {
        container.setItem(slot, undefined);
      }
      return true;
    }
  }
  return false;
}

function getMainhand(player) {
  const container = getContainer(player);
  if (!container) {
    return undefined;
  }
  return container.getItem(player.selectedSlotIndex);
}

function getOffhand(player) {
  try {
    const equippable = player.getComponent("minecraft:equippable");
    return equippable ? equippable.getEquipment(EquipmentSlot.Offhand) : undefined;
  } catch (error) {
    return undefined;
  }
}

function isHolding(player, typeId) {
  const main = getMainhand(player);
  if (main && main.typeId === typeId) {
    return true;
  }
  const off = getOffhand(player);
  return Boolean(off && off.typeId === typeId);
}

function isCreative(player) {
  try {
    return String(player.getGameMode()).toLowerCase() === "creative";
  } catch (error) {
    return false;
  }
}

function consumeSelectedItem(player, itemStack) {
  if (isCreative(player)) {
    return;
  }
  const container = getContainer(player);
  if (!container) {
    return;
  }
  const slot = player.selectedSlotIndex;
  if (itemStack.amount > 1) {
    itemStack.amount -= 1;
    container.setItem(slot, itemStack);
  } else {
    container.setItem(slot, undefined);
  }
}

function nearestPlayer(dimension, location, maxDistance) {
  let best = undefined;
  let bestDist = Infinity;
  for (const player of dimension.getPlayers({ location, maxDistance })) {
    const dx = player.location.x - location.x;
    const dy = player.location.y - location.y;
    const dz = player.location.z - location.z;
    const dist = dx * dx + dy * dy + dz * dz;
    if (dist < bestDist) {
      bestDist = dist;
      best = player;
    }
  }
  return best ? { player: best, distance: Math.sqrt(bestDist) } : undefined;
}

function shootProjectile(dimension, projectileType, origin, aim, speed, lift) {
  const dx = aim.x - origin.x;
  const dy = aim.y - origin.y;
  const dz = aim.z - origin.z;
  const length = Math.hypot(dx, dy, dz) || 1;
  const nx = dx / length;
  const ny = dy / length;
  const nz = dz / length;
  const projectile = dimension.spawnEntity(projectileType, origin);
  const component = projectile.getComponent("minecraft:projectile");
  if (component) {
    component.shoot({ x: nx * speed, y: (ny + lift) * speed, z: nz * speed });
  }
}

// ---------------------------------------------------------------------------
// Item actions: boss summon, Slime Staff, Poison Dart, Stinger Bow
// ---------------------------------------------------------------------------

function trySummonBoss(player, itemStack) {
  if (!player || !itemStack) {
    return;
  }
  const spec = SUMMON_ITEMS[itemStack.typeId];
  if (!spec) {
    return;
  }
  const now = system.currentTick;
  const last = lastSummonTick.get(player.id);
  if (last !== undefined && now - last < USE_GUARD_TICKS) {
    return;
  }
  lastSummonTick.set(player.id, now);

  const view = player.getViewDirection();
  const location = player.location;
  const spawn = {
    x: location.x + view.x * spec.forward,
    y: location.y + spec.yOffset,
    z: location.z + view.z * spec.forward,
  };
  try {
    const boss = player.dimension.spawnEntity(spec.entity, spawn);
    consumeSelectedItem(player, itemStack);
    player.dimension.playSound(spec.sound, boss.location, { volume: 0.8, pitch: 1.4 });
  } catch (error) {
    warnOnce("summon", error);
  }
}

function useSlimeStaff(player, itemStack) {
  if (!player || !itemStack || itemStack.typeId !== IDS.slimeStaff) {
    return;
  }
  const now = system.currentTick;
  const last = lastStaffTick.get(player.id);
  if (last !== undefined && now - last < 20) {
    return;
  }
  lastStaffTick.set(player.id, now);

  const existing = player.dimension.getEntities({ type: IDS.friendlySlime, location: player.location, maxDistance: 24 });
  if (existing.length >= MAX_FRIENDLY_SLIMES) {
    player.onScreenDisplay.setActionBar("§cSlime Staff: " + MAX_FRIENDLY_SLIMES + "/" + MAX_FRIENDLY_SLIMES + " slimes active");
    return;
  }
  const view = player.getViewDirection();
  const location = player.location;
  const spawn = { x: location.x + view.x * 2.0, y: location.y + 0.6, z: location.z + view.z * 2.0 };
  try {
    player.dimension.spawnEntity(IDS.friendlySlime, spawn);
    player.dimension.playSound("mob.slime.small", spawn, { volume: 0.7, pitch: 1.3 });
  } catch (error) {
    warnOnce("slime_staff", error);
  }
}

function throwPoisonDart(player, itemStack) {
  if (!player || !itemStack || itemStack.typeId !== IDS.poisonDart) {
    return;
  }
  const now = system.currentTick;
  const last = lastDartTick.get(player.id);
  if (last !== undefined && now - last < 10) {
    return;
  }
  lastDartTick.set(player.id, now);

  const view = player.getViewDirection();
  const head = player.getHeadLocation();
  const origin = { x: head.x + view.x * 0.8, y: head.y - 0.1 + view.y * 0.8, z: head.z + view.z * 0.8 };
  try {
    const dart = player.dimension.spawnEntity(IDS.poisonDartProjectile, origin);
    const component = dart.getComponent("minecraft:projectile");
    if (component) {
      component.shoot({ x: view.x * 1.6, y: view.y * 1.6, z: view.z * 1.6 });
    }
    consumeSelectedItem(player, itemStack);
    player.dimension.playSound("random.bow", head, { volume: 0.6, pitch: 1.2 });
  } catch (error) {
    warnOnce("poison_dart", error);
  }
}

// Stinger Bow: fired by tap / right-click (custom component + itemUse fallback).
// Fires Stinger Arrows first, Poison Darts as fallback.
function fireStingerBow(player) {
  if (!player) {
    return;
  }
  const now = system.currentTick;
  const last = lastBowTick.get(player.id);
  if (last !== undefined && now - last < 8) {
    return;
  }
  lastBowTick.set(player.id, now);

  let ammo = IDS.stingerArrow;
  let projectile = IDS.stingerArrowProjectile;
  let speed = 2.5;
  if (!hasItem(player, ammo)) {
    ammo = IDS.poisonDart;
    projectile = IDS.poisonDartProjectile;
    speed = 2.0;
    if (!hasItem(player, ammo)) {
      player.onScreenDisplay.setActionBar("§cStinger Bow needs Stinger Arrows or Poison Darts");
      return;
    }
  }
  if (!isCreative(player)) {
    consumeItemById(player, ammo);
  }
  const view = player.getViewDirection();
  const head = player.getHeadLocation();
  const origin = { x: head.x + view.x * 0.7, y: head.y - 0.1 + view.y * 0.7, z: head.z + view.z * 0.7 };
  try {
    const projectileEntity = player.dimension.spawnEntity(projectile, origin);
    const component = projectileEntity.getComponent("minecraft:projectile");
    if (component) {
      component.shoot({ x: view.x * speed, y: view.y * speed, z: view.z * speed });
    }
  } catch (error) {
    warnOnce("bow_projectile", error);
  }
  try {
    player.dimension.playSound("random.bow", head, { volume: 0.8, pitch: 1.1 });
  } catch (error) {
    // ignore sound errors
  }
}

// ---------------------------------------------------------------------------
// Binoculars (hold to zoom), Shield dash, Eye of Cthulhu phase 2
// ---------------------------------------------------------------------------

function zoomIn(player) {
  if (zoomed.has(player.id)) {
    return;
  }
  zoomed.add(player.id);
  try {
    player.runCommand("camera @s fov_set 30 0.15 linear");
  } catch (error) {
    warnOnce("binoculars_fov", error);
  }
  try {
    player.addEffect("night_vision", 100, { amplifier: 0, showParticles: false });
  } catch (error) {
    // ignore
  }
}

function zoomOut(player) {
  if (!zoomed.has(player.id)) {
    return;
  }
  zoomed.delete(player.id);
  try {
    player.runCommand("camera @s fov_clear 0.2 linear");
  } catch (error) {
    warnOnce("binoculars_fov_clear", error);
  }
}

function startDash(player, now) {
  const next = nextDashTick.get(player.id);
  if (next !== undefined && now < next) {
    return;
  }
  nextDashTick.set(player.id, now + 30);
  const view = player.getViewDirection();
  const length = Math.hypot(view.x, view.z) || 1;
  const dir = { x: view.x / length, z: view.z / length };
  dashState.set(player.id, { until: now + 8, dir, hit: new Set() });
  try {
    player.applyKnockback({ x: dir.x * 1.6, z: dir.z * 1.6 }, 0.15);
  } catch (error) {
    warnOnce("dash", error);
  }
  try {
    player.addEffect("resistance", 15, { amplifier: 3, showParticles: false });
  } catch (error) {
    // ignore
  }
  try {
    player.dimension.playSound("mob.phantom.swoop", player.location, { volume: 0.6, pitch: 1.5 });
  } catch (error) {
    // ignore
  }
}

// ---------------------------------------------------------------------------
// Interval task: player items (10 ticks)
// ---------------------------------------------------------------------------

function tickPlayers(now) {
  for (const player of world.getAllPlayers()) {
    try {
      // Royal Gel: pacify Blue Slime and Green Slime.
      const carried = hasItem(player, IDS.royalGel);
      const tagged = player.hasTag("royal_gel");
      if (carried && !tagged) {
        player.addTag("royal_gel");
      } else if (!carried && tagged) {
        player.removeTag("royal_gel");
      }

      // Depth Meter: action bar readout.
      if (hasItem(player, IDS.depthMeter)) {
        const depth = Math.round(SEA_LEVEL - player.location.y);
        const side = depth >= 0 ? "below sea level" : "above sea level";
        player.onScreenDisplay.setActionBar("§7Depth: §f" + Math.abs(depth) + " m §7(" + side + ")");
      }

      // Binoculars: keep Night Vision while zoomed.
      if (zoomed.has(player.id)) {
        player.addEffect("night_vision", 100, { amplifier: 0, showParticles: false });
      }

      // Shield of Cthulhu: guard while sneaking and holding the shield.
      if (player.isSneaking && isHolding(player, IDS.shield)) {
        player.addEffect("resistance", 30, { amplifier: 2, showParticles: false });
      }

      // Asphalt: Speed II while standing on the block.
      const below = player.dimension.getBlock({
        x: Math.floor(player.location.x),
        y: Math.floor(player.location.y - 0.2),
        z: Math.floor(player.location.z),
      });
      if (below && below.typeId === IDS.asphalt) {
        player.addEffect("speed", 40, { amplifier: 1, showParticles: false });
      }
    } catch (error) {
      warnOnce("tick_players", error);
    }
  }
}

// ---------------------------------------------------------------------------
// Interval task: boss minions (20 ticks)
// ---------------------------------------------------------------------------

function tickBossMinions(now) {
  for (const dimensionId of DIMENSIONS) {
    let dimension;
    try {
      dimension = world.getDimension(dimensionId);
    } catch (error) {
      continue;
    }
    for (const config of BOSS_MINIONS) {
      let bosses;
      try {
        bosses = dimension.getEntities({ type: config.bossType });
      } catch (error) {
        warnOnce("minion_query", error);
        continue;
      }
      for (const boss of bosses) {
        try {
          const players = dimension.getPlayers({ location: boss.location, maxDistance: config.radius });
          if (players.length === 0) {
            continue;
          }
          const key = boss.id + "|" + config.minionType;
          const next = nextMinionTick.get(key);
          if (next !== undefined && now < next) {
            continue;
          }
          const existing = dimension.getEntities({ type: config.minionType, location: boss.location, maxDistance: config.radius });
          if (existing.length >= config.cap) {
            nextMinionTick.set(key, now + 40);
            continue;
          }
          nextMinionTick.set(key, now + config.interval);
          const count = Math.min(config.count, config.cap - existing.length);
          for (let i = 0; i < count; i++) {
            const angle = Math.random() * Math.PI * 2;
            const radius = 1.6 + Math.random() * 1.4;
            const spawn = {
              x: boss.location.x + Math.cos(angle) * radius,
              y: boss.location.y + config.yOffset,
              z: boss.location.z + Math.sin(angle) * radius,
            };
            dimension.spawnEntity(config.minionType, spawn);
          }
          dimension.playSound(config.sound, boss.location, { volume: 1.0, pitch: config.pitch });
        } catch (error) {
          warnOnce("boss_minion", error);
        }
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Interval task: Hornet and Antlion ranged attacks + Antlion contact damage (10 ticks)
// ---------------------------------------------------------------------------

function tickShooters(now) {
  for (const dimensionId of DIMENSIONS) {
    let dimension;
    try {
      dimension = world.getDimension(dimensionId);
    } catch (error) {
      continue;
    }
    for (const config of SHOOTERS) {
      let mobs;
      try {
        mobs = dimension.getEntities({ type: config.type });
      } catch (error) {
        warnOnce("shooter_query", error);
        continue;
      }
      for (const mob of mobs) {
        try {
          const target = nearestPlayer(dimension, mob.location, config.maxRange);
          if (!target) {
            continue;
          }
          const aim = {
            x: target.player.location.x,
            y: target.player.location.y + config.aimHeight,
            z: target.player.location.z,
          };
          // Antlion contact damage.
          if (config.contactDamage > 0 && target.distance <= config.contactRange) {
            const key = mob.id + "|contact";
            const nextHit = nextContactTick.get(key);
            if (nextHit === undefined || now >= nextHit) {
              nextContactTick.set(key, now + 20);
              target.player.applyDamage(config.contactDamage, { cause: "entityAttack", damagingEntity: mob });
            }
          }
          if (target.distance < config.minRange) {
            continue;
          }
          const next = nextShotTick.get(mob.id);
          if (next !== undefined && now < next) {
            continue;
          }
          nextShotTick.set(mob.id, now + config.cooldownMin + Math.random() * (config.cooldownMax - config.cooldownMin));
          const origin = { x: mob.location.x, y: mob.location.y + config.yOffset, z: mob.location.z };
          const dx = aim.x - origin.x;
          const dz = aim.z - origin.z;
          const flat = Math.hypot(dx, dz) || 1;
          const spawn = { x: origin.x + (dx / flat) * config.forward, y: origin.y, z: origin.z + (dz / flat) * config.forward };
          const lift = Math.min(0.25, config.lift + target.distance * 0.015);
          if (config.faceTarget) {
            try {
              mob.teleport(mob.location, { facingLocation: aim });
            } catch (error) {
              // ignore facing errors
            }
          }
          shootProjectile(dimension, config.projectile, spawn, aim, config.speed, lift);
        } catch (error) {
          warnOnce("shooter_fire", error);
        }
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Interval task: script-driven flyer chase (2 ticks)
// ---------------------------------------------------------------------------

function blockPassable(dimension, x, y, z) {
  const block = dimension.getBlock({ x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) });
  if (!block) {
    return true;
  }
  return block.isAir || block.isLiquid || PASSABLE_BLOCKS.has(block.typeId);
}

function canOccupy(dimension, pos, width, height) {
  const half = width > 1.0 ? width / 2 - 0.15 : 0;
  const offsets = half > 0 ? [-half, 0, half] : [0];
  const heights = height > 1.0 ? [0.25, height * 0.5, height - 0.25] : [0.25, Math.max(0.3, height - 0.15)];
  for (const ox of offsets) {
    for (const oz of offsets) {
      for (const dy of heights) {
        if (!blockPassable(dimension, pos.x + ox, pos.y + dy, pos.z + oz)) {
          return false;
        }
      }
    }
  }
  return true;
}

function tryMoveFlyer(dimension, entity, config, dir, step, aim) {
  const base = entity.location;
  if (config.ignoreBlocks) {
    // Boss only (Eye of Cthulhu): flies straight through blocks toward the player.
    try {
      entity.teleport({ x: base.x + dir.x * step, y: base.y + dir.y * step, z: base.z + dir.z * step }, { facingLocation: aim });
      return true;
    } catch (error) {
      return false;
    }
  }
  const candidates = [
    { x: base.x + dir.x * step, y: base.y + dir.y * step, z: base.z + dir.z * step },
    { x: base.x, y: base.y + Math.max(0.25, step * 1.3), z: base.z },
    { x: base.x + dir.x * step, y: base.y, z: base.z + dir.z * step },
  ];
  for (const next of candidates) {
    if (!canOccupy(dimension, next, config.width, config.height)) {
      continue;
    }
    try {
      entity.teleport(next, { facingLocation: aim });
      return true;
    } catch (error) {
      // try the next candidate
    }
  }
  return false;
}

function tickFlyers(now) {
  for (const dimensionId of DIMENSIONS) {
    let dimension;
    try {
      dimension = world.getDimension(dimensionId);
    } catch (error) {
      continue;
    }
    for (const config of FLYERS) {
      let mobs;
      try {
        mobs = dimension.getEntities({ type: config.type });
      } catch (error) {
        warnOnce("flyer_query", error);
        continue;
      }
      for (const mob of mobs) {
        try {
          const target = nearestPlayer(dimension, mob.location, config.radius);
          if (!target) {
            continue;
          }
          const aim = {
            x: target.player.location.x,
            y: target.player.location.y + config.aim,
            z: target.player.location.z,
          };
          const dx = aim.x - mob.location.x;
          const dy = aim.y - mob.location.y;
          const dz = aim.z - mob.location.z;
          const distance = Math.hypot(dx, dy, dz) || 1;
          const dir = { x: dx / distance, y: dy / distance, z: dz / distance };

          // Contact damage.
          if (target.distance <= config.reach) {
            const key = mob.id + "|hit";
            const nextHit = nextContactTick.get(key);
            if (nextHit === undefined || now >= nextHit) {
              nextContactTick.set(key, now + config.cooldown);
              let damage = config.damage;
              if (config.phaseTwoDamage) {
                const variant = mob.getComponent("minecraft:variant");
                if (variant && variant.value === 1) {
                  damage = config.phaseTwoDamage;
                }
              }
              target.player.applyDamage(damage, { cause: "entityAttack", damagingEntity: mob });
            }
          }

          // Move toward the player unless already in reach.
          if (target.distance > config.reach) {
            tryMoveFlyer(dimension, mob, config, dir, config.step, aim);
          } else {
            try {
              mob.teleport(mob.location, { facingLocation: aim });
            } catch (error) {
              // ignore facing errors
            }
          }
        } catch (error) {
          warnOnce("flyer_" + config.type, error);
        }
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Interval task: Friendly Slime contact damage (10 ticks)
// ---------------------------------------------------------------------------

function tickFriendlySlimes(now) {
  for (const dimensionId of DIMENSIONS) {
    let dimension;
    try {
      dimension = world.getDimension(dimensionId);
    } catch (error) {
      continue;
    }
    let slimes;
    try {
      slimes = dimension.getEntities({ type: IDS.friendlySlime });
    } catch (error) {
      warnOnce("friendly_query", error);
      continue;
    }
    for (const slime of slimes) {
      try {
        const targets = dimension.getEntities({ location: slime.location, maxDistance: 1.6, families: ["monster"] });
        for (const target of targets) {
          if (!target || target.typeId === IDS.friendlySlime) {
            continue;
          }
          const key = slime.id + "|" + target.id;
          const nextHit = nextContactTick.get(key);
          if (nextHit !== undefined && now < nextHit) {
            continue;
          }
          nextContactTick.set(key, now + 20);
          target.applyDamage(3, { cause: "entityAttack", damagingEntity: slime });
        }
      } catch (error) {
        warnOnce("friendly_damage", error);
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Interval task: Eye of Cthulhu and Servants despawn in the morning (20 ticks)
// ---------------------------------------------------------------------------

function tickMorning() {
  let time;
  try {
    time = world.getTimeOfDay();
  } catch (error) {
    return;
  }
  if (time < MORNING_START || time > MORNING_END) {
    return;
  }
  for (const dimensionId of DIMENSIONS) {
    let dimension;
    try {
      dimension = world.getDimension(dimensionId);
    } catch (error) {
      continue;
    }
    for (const typeId of MORNING_DESPAWN) {
      let entities;
      try {
        entities = dimension.getEntities({ type: typeId });
      } catch (error) {
        continue;
      }
      for (const entity of entities) {
        try {
          if (typeId === IDS.eyeOfCthulhu) {
            dimension.playSound("mob.phantom.death", entity.location, { volume: 1.0, pitch: 0.5 });
          }
          entity.remove();
        } catch (error) {
          warnOnce("morning_despawn", error);
        }
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Interval task: Shield dash hit detection (2 ticks)
// ---------------------------------------------------------------------------

function tickDashes(now) {
  for (const [playerId, dash] of dashState) {
    if (now > dash.until) {
      dashState.delete(playerId);
      continue;
    }
    let player;
    for (const candidate of world.getAllPlayers()) {
      if (candidate.id === playerId) {
        player = candidate;
        break;
      }
    }
    if (!player) {
      dashState.delete(playerId);
      continue;
    }
    let entities;
    try {
      entities = player.dimension.getEntities({ location: player.location, maxDistance: 2.2 });
    } catch (error) {
      continue;
    }
    for (const entity of entities) {
      if (entity.id === playerId || dash.hit.has(entity.id)) {
        continue;
      }
      if (entity.typeId === "minecraft:player" || entity.typeId === IDS.friendlySlime) {
        continue;
      }
      if (!entity.getComponent("minecraft:health")) {
        continue;
      }
      dash.hit.add(entity.id);
      try {
        entity.applyDamage(4, { cause: "entityAttack", damagingEntity: player });
        entity.applyKnockback({ x: dash.dir.x * 0.9, z: dash.dir.z * 0.9 }, 0.35);
      } catch (error) {
        // ignore
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Interval and subscription registration (guarded, intervals first)
// ---------------------------------------------------------------------------

function startLoop(key, intervalTicks, fn) {
  try {
    system.runInterval(() => {
      try {
        fn(system.currentTick);
      } catch (error) {
        warnOnce(key, error);
      }
    }, intervalTicks);
  } catch (error) {
    warnOnce("loop:" + key, error);
  }
}

function listen(key, register) {
  try {
    register();
  } catch (error) {
    warnOnce("listen:" + key, error);
  }
}

console.info("[terraria_mobs] script loaded v" + VERSION);

startLoop("players", 10, tickPlayers);
startLoop("boss_minions", 20, tickBossMinions);
startLoop("shooters", 10, tickShooters);
startLoop("flyers", 2, tickFlyers);
startLoop("friendly_slimes", 10, tickFriendlySlimes);
startLoop("morning", 20, tickMorning);
startLoop("dashes", 2, tickDashes);

listen("startup", () => {
  system.beforeEvents.startup.subscribe((event) => {
    const registry = event.itemComponentRegistry;
    if (!registry) {
      warnOnce("startup_registry", "itemComponentRegistry is unavailable");
      return;
    }
    registry.registerCustomComponent("terraria:boss_summon", {
      onUse(useEvent) {
        trySummonBoss(useEvent.source, useEvent.itemStack);
      },
    });
    registry.registerCustomComponent("terraria:slime_staff", {
      onUse(useEvent) {
        useSlimeStaff(useEvent.source, useEvent.itemStack);
      },
    });
    registry.registerCustomComponent("terraria:poison_dart", {
      onUse(useEvent) {
        throwPoisonDart(useEvent.source, useEvent.itemStack);
      },
    });
    registry.registerCustomComponent("terraria:stinger_bow", {
      onUse(useEvent) {
        fireStingerBow(useEvent.source);
      },
    });
  });
});

// Fallback trigger if a custom component does not fire (guards prevent duplicates).
listen("itemUse", () => {
  world.afterEvents.itemUse.subscribe((event) => {
    const id = event.itemStack ? event.itemStack.typeId : "";
    if (SUMMON_ITEMS[id]) {
      trySummonBoss(event.source, event.itemStack);
    } else if (id === IDS.slimeStaff) {
      useSlimeStaff(event.source, event.itemStack);
    } else if (id === IDS.poisonDart) {
      throwPoisonDart(event.source, event.itemStack);
    } else if (id === IDS.stingerBow) {
      fireStingerBow(event.source);
    }
  });
});

// Binoculars: hold use to zoom in, release to reset.
listen("itemStartUse", () => {
  world.afterEvents.itemStartUse.subscribe((event) => {
    if (event.itemStack && event.itemStack.typeId === IDS.binoculars) {
      zoomIn(event.source);
    }
  });
});
listen("itemReleaseUse", () => {
  world.afterEvents.itemReleaseUse.subscribe((event) => {
    if (event.source) {
      zoomOut(event.source);
    }
  });
});
listen("itemStopUse", () => {
  world.afterEvents.itemStopUse.subscribe((event) => {
    if (event.source) {
      zoomOut(event.source);
    }
  });
});

// Shield of Cthulhu: double-tap Jump while holding the shield to dash.
listen("playerButtonInput", () => {
  world.afterEvents.playerButtonInput.subscribe((event) => {
    if (event.button !== InputButton.Jump || event.newButtonState !== ButtonState.Pressed) {
      return;
    }
    const player = event.player;
    if (!isHolding(player, IDS.shield)) {
      lastShieldTap.delete(player.id);
      return;
    }
    const now = system.currentTick;
    const last = lastShieldTap.get(player.id);
    lastShieldTap.set(player.id, now);
    if (last !== undefined && now - last <= 8) {
      lastShieldTap.delete(player.id);
      startDash(player, now);
    }
  });
});

// Poison Dart: poison the entity it hits.
listen("projectileHitEntity", () => {
  world.afterEvents.projectileHitEntity.subscribe((event) => {
    try {
      if (!event.projectile || event.projectile.typeId !== IDS.poisonDartProjectile) {
        return;
      }
      const info = event.getEntityHit();
      const target = info ? info.entity : undefined;
      if (target) {
        target.addEffect("poison", 60, { amplifier: 0 });
      }
    } catch (error) {
      warnOnce("dart_poison", error);
    }
  });
});

// Eye of Cthulhu: phase 2 at 50% HP.
listen("entityHealthChanged", () => {
  world.afterEvents.entityHealthChanged.subscribe((event) => {
    try {
      const { entity, oldValue, newValue } = event;
      if (!entity || entity.typeId !== IDS.eyeOfCthulhu) {
        return;
      }
      if (oldValue > 100 && newValue <= 100 && newValue > 0) {
        entity.triggerEvent("terraria:phase_two");
        entity.dimension.playSound("mob.phantom.swoop", entity.location, { volume: 1.0, pitch: 0.7 });
      }
    } catch (error) {
      warnOnce("phase_two", error);
    }
  });
});

listen("playerLeave", () => {
  world.afterEvents.playerLeave.subscribe((event) => {
    const id = event.playerId;
    zoomed.delete(id);
    lastSummonTick.delete(id);
    lastStaffTick.delete(id);
    lastDartTick.delete(id);
    lastBowTick.delete(id);
    lastShieldTap.delete(id);
    nextDashTick.delete(id);
    dashState.delete(id);
  });
});
