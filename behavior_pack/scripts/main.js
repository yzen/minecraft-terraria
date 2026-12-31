// Terraria Mobs — gameplay script.
// Stable @minecraft/server 2.0.0 API (Minecraft 1.26.x). No experimental toggles.
//
// Features:
//  - Boss summon items (Suspicious Looking Eye, Slime Crown).
//  - Eye of Cthulhu phase 2 at 50% HP.
//  - Boss minion spawns (King Slime -> Blue Slimes, Eye of Cthulhu -> Servants).
//  - Script ranged attacks for Hornet (stingers) and Antlion (sand balls).
//  - Slime Staff friendly slimes.
//  - Depth Meter readout, Royal Gel pacify tag, Binoculars zoom, Shield of Cthulhu guard + dash.
//  - Poison Dart throw, Asphalt speed boost.

import { world, system, InputButton, ButtonState, EquipmentSlot } from "@minecraft/server";

const IDS = {
  suspiciousEye: "terraria:suspicious_looking_eye",
  slimeCrown: "terraria:slime_crown",
  slimeStaff: "terraria:slime_staff",
  depthMeter: "terraria:depth_meter",
  royalGel: "terraria:royal_gel",
  binoculars: "terraria:binoculars",
  shield: "terraria:shield_of_cthulhu",
  poisonDart: "terraria:poison_dart",
  friendlySlime: "terraria:friendly_slime",
  blueSlime: "terraria:blue_slime",
  kingSlime: "terraria:king_slime",
  eyeOfCthulhu: "terraria:eye_of_cthulhu",
  servant: "terraria:servant_of_cthulhu",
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

const SHOOTERS = [
  { type: IDS.hornet, projectile: IDS.stingerProjectile, minRange: 2.0, maxRange: 14.0, cooldownMin: 30, cooldownMax: 50, speed: 1.8, aimHeight: 1.1, yOffset: 0.5, forward: 1.0, lift: 0.02 },
  { type: IDS.antlion, projectile: IDS.sandBallProjectile, minRange: 2.0, maxRange: 10.0, cooldownMin: 40, cooldownMax: 70, speed: 1.15, aimHeight: 0.9, yOffset: 0.7, forward: 0.9, lift: 0.08 },
];

// Per-player / per-entity state.
const lastSummonTick = new Map();
const lastStaffTick = new Map();
const lastDartTick = new Map();
const lastShieldTap = new Map();
const nextDashTick = new Map();
const dashState = new Map(); // player id -> { until, dir, hit }
const zoomed = new Set(); // player ids currently zoomed with Binoculars
const nextMinionTick = new Map(); // boss id + minion type -> tick
const nextShotTick = new Map(); // shooter entity id -> tick

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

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
// Boss summon items and Slime Staff / Poison Dart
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
    console.warn("[terraria_mobs] summon failed: " + error);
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
    console.warn("[terraria_mobs] slime staff failed: " + error);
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
    console.warn("[terraria_mobs] poison dart failed: " + error);
  }
}

// ---------------------------------------------------------------------------
// Binoculars (hold to zoom), Shield dash (double-tap Jump), Eyes of Cthulhu
// ---------------------------------------------------------------------------

function zoomIn(player) {
  if (zoomed.has(player.id)) {
    return;
  }
  zoomed.add(player.id);
  // Bedrock camera command: fov_set is stable in current versions. It needs cheats enabled.
  try {
    player.runCommand("camera @s fov_set 30 0.15 linear");
  } catch (error) {
    console.warn("[terraria_mobs] camera fov_set failed (cheats required): " + error);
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
    console.warn("[terraria_mobs] camera fov_clear failed: " + error);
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
    console.warn("[terraria_mobs] dash failed: " + error);
  }
  try {
    player.addEffect("resistance", 15, { amplifier: 3, showParticles: false });
  } catch (error) {
    // ignore
  }
  player.dimension.playSound("mob.phantom.swoop", player.location, { volume: 0.6, pitch: 1.5 });
}

// ---------------------------------------------------------------------------
// Periodic simulation (every 10 ticks)
// ---------------------------------------------------------------------------

function tickPlayers(now) {
  for (const player of world.getAllPlayers()) {
    try {
      // Royal Gel: pacify Terraria slimes.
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
      // Skip this player for this tick.
    }
  }
}

function tickBossMinions(now) {
  for (const dimensionId of DIMENSIONS) {
    let dimension;
    try {
      dimension = world.getDimension(dimensionId);
    } catch (error) {
      continue;
    }
    for (const config of BOSS_MINIONS) {
      for (const boss of dimension.getEntities({ type: config.bossType })) {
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
          try {
            dimension.spawnEntity(config.minionType, spawn);
          } catch (error) {
            // ignore
          }
        }
        try {
          dimension.playSound(config.sound, boss.location, { volume: 1.0, pitch: config.pitch });
        } catch (error) {
          // ignore
        }
      }
    }
  }
}

function tickShooters(now) {
  for (const dimensionId of DIMENSIONS) {
    let dimension;
    try {
      dimension = world.getDimension(dimensionId);
    } catch (error) {
      continue;
    }
    for (const config of SHOOTERS) {
      for (const mob of dimension.getEntities({ type: config.type })) {
        const target = nearestPlayer(dimension, mob.location, config.maxRange);
        if (!target || target.distance < config.minRange) {
          continue;
        }
        const next = nextShotTick.get(mob.id);
        if (next !== undefined && now < next) {
          continue;
        }
        nextShotTick.set(mob.id, now + config.cooldownMin + Math.random() * (config.cooldownMax - config.cooldownMin));
        const origin = { x: mob.location.x, y: mob.location.y + config.yOffset, z: mob.location.z };
        const aim = { x: target.player.location.x, y: target.player.location.y + config.aimHeight, z: target.player.location.z };
        // Move the spawn point toward the target so the projectile clears the shooter.
        const dx = aim.x - origin.x;
        const dz = aim.z - origin.z;
        const flat = Math.hypot(dx, dz) || 1;
        const spawn = { x: origin.x + (dx / flat) * config.forward, y: origin.y, z: origin.z + (dz / flat) * config.forward };
        const lift = Math.min(0.25, config.lift + target.distance * 0.015);
        try {
          shootProjectile(dimension, config.projectile, spawn, aim, config.speed, lift);
        } catch (error) {
          // ignore
        }
      }
    }
  }
}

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
// Event wiring
// ---------------------------------------------------------------------------

system.beforeEvents.startup.subscribe((event) => {
  const registry = event.itemComponentRegistry;
  if (!registry) {
    console.warn("[terraria_mobs] itemComponentRegistry is unavailable");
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
});

// Fallback trigger if a custom component does not fire (guards prevent duplicates).
world.afterEvents.itemUse.subscribe((event) => {
  const id = event.itemStack ? event.itemStack.typeId : "";
  if (SUMMON_ITEMS[id]) {
    trySummonBoss(event.source, event.itemStack);
  } else if (id === IDS.slimeStaff) {
    useSlimeStaff(event.source, event.itemStack);
  } else if (id === IDS.poisonDart) {
    throwPoisonDart(event.source, event.itemStack);
  }
});

// Binoculars: hold use to zoom in, release to reset.
world.afterEvents.itemStartUse.subscribe((event) => {
  if (event.itemStack && event.itemStack.typeId === IDS.binoculars) {
    zoomIn(event.source);
  }
});
world.afterEvents.itemReleaseUse.subscribe((event) => {
  if (event.source) {
    zoomOut(event.source);
  }
});
world.afterEvents.itemStopUse.subscribe((event) => {
  if (event.source) {
    zoomOut(event.source);
  }
});

// Shield of Cthulhu: double-tap Jump while holding the shield to dash.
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

// Poison Dart: poison the entity it hits.
world.afterEvents.projectileHitEntity.subscribe((event) => {
  if (!event.projectile || event.projectile.typeId !== IDS.poisonDartProjectile) {
    return;
  }
  try {
    const info = event.getEntityHit();
    const target = info ? info.entity : undefined;
    if (target) {
      target.addEffect("poison", 60, { amplifier: 0 });
    }
  } catch (error) {
    // ignore
  }
});

// Eye of Cthulhu: phase 2 at 50% HP.
world.afterEvents.entityHealthChanged.subscribe((event) => {
  const { entity, oldValue, newValue } = event;
  if (!entity || entity.typeId !== IDS.eyeOfCthulhu) {
    return;
  }
  if (oldValue > 100 && newValue <= 100 && newValue > 0) {
    try {
      entity.triggerEvent("terraria:phase_two");
      entity.dimension.playSound("mob.phantom.swoop", entity.location, { volume: 1.0, pitch: 0.7 });
    } catch (error) {
      console.warn("[terraria_mobs] phase two failed: " + error);
    }
  }
});

world.afterEvents.playerLeave.subscribe((event) => {
  const id = event.playerId;
  zoomed.delete(id);
  lastSummonTick.delete(id);
  lastStaffTick.delete(id);
  lastDartTick.delete(id);
  lastShieldTap.delete(id);
  nextDashTick.delete(id);
  dashState.delete(id);
});

system.runInterval(() => {
  const now = system.currentTick;
  tickPlayers(now);
  tickBossMinions(now);
  tickShooters(now);
}, 10);

system.runInterval(() => {
  tickDashes(system.currentTick);
}, 2);
