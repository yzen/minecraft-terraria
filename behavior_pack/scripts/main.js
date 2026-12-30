// Terraria Mobs — boss summon items and Eye of Cthulhu phase 2.
// Stable @minecraft/server 1.11.0 API (Minecraft 1.21.0+). No experimental toggles.

import { world, system } from "@minecraft/server";

const SUMMON_ITEMS = {
  "terraria:suspicious_looking_eye": {
    entity: "terraria:eye_of_cthulhu",
    forward: 6,
    yOffset: 3,
    sound: "mob.wither.spawn",
  },
  "terraria:slime_crown": {
    entity: "terraria:king_slime",
    forward: 8,
    yOffset: 1,
    sound: "mob.wither.spawn",
  },
};

const EYE_TYPE = "terraria:eye_of_cthulhu";
const EYE_PHASE_TWO_HEALTH = 100; // half of the 200 HP pool
const USE_GUARD_TICKS = 10;

const lastUseTick = new Map(); // player id -> tick of the last accepted use

function isCreative(player) {
  try {
    return String(player.getGameMode()).toLowerCase() === "creative";
  } catch (error) {
    return false;
  }
}

function consumeItem(player, itemStack) {
  if (isCreative(player)) {
    return;
  }
  const inventory = player.getComponent("minecraft:inventory");
  const container = inventory ? inventory.container : undefined;
  if (!container) {
    return;
  }
  const slot = player.selectedSlotIndex !== undefined ? player.selectedSlotIndex : player.selectedSlot;
  if (itemStack.amount > 1) {
    itemStack.amount -= 1;
    container.setItem(slot, itemStack);
  } else {
    container.setItem(slot, undefined);
  }
}

function trySummon(player, itemStack) {
  if (!player || !itemStack) {
    return;
  }
  const spec = SUMMON_ITEMS[itemStack.typeId];
  if (!spec) {
    return;
  }
  const now = system.currentTick;
  const last = lastUseTick.get(player.id);
  if (last !== undefined && now - last < USE_GUARD_TICKS) {
    return;
  }
  lastUseTick.set(player.id, now);

  const view = player.getViewDirection();
  const location = player.location;
  const spawn = {
    x: location.x + view.x * spec.forward,
    y: location.y + spec.yOffset,
    z: location.z + view.z * spec.forward,
  };
  try {
    const boss = player.dimension.spawnEntity(spec.entity, spawn);
    consumeItem(player, itemStack);
    player.dimension.playSound(spec.sound, boss.location, { volume: 0.8, pitch: 1.4 });
  } catch (error) {
    console.warn("[terraria_mobs] summon failed: " + error);
  }
}

// Primary trigger: custom item component (minecraft:custom_components: ["terraria:boss_summon"]).
world.beforeEvents.worldInitialize.subscribe((event) => {
  const registry = event.itemComponentRegistry;
  if (!registry) {
    return;
  }
  registry.registerCustomComponent("terraria:boss_summon", {
    onUse(useEvent) {
      trySummon(useEvent.source, useEvent.itemStack);
    },
  });
});

// Fallback trigger: right-click or tap with the item (guarded against duplicate fires).
world.afterEvents.itemUse.subscribe((event) => {
  const spec = SUMMON_ITEMS[event.itemStack ? event.itemStack.typeId : ""];
  if (spec) {
    trySummon(event.source, event.itemStack);
  }
});

// Eye of Cthulhu enters phase 2 when its health crosses 50%.
world.afterEvents.entityHealthChanged.subscribe((event) => {
  const { entity, oldValue, newValue } = event;
  if (!entity || entity.typeId !== EYE_TYPE) {
    return;
  }
  if (oldValue > EYE_PHASE_TWO_HEALTH && newValue <= EYE_PHASE_TWO_HEALTH && newValue > 0) {
    try {
      entity.triggerEvent("terraria:phase_two");
      entity.dimension.playSound("mob.phantom.swoop", entity.location, { volume: 1.0, pitch: 0.7 });
    } catch (error) {
      console.warn("[terraria_mobs] phase two failed: " + error);
    }
  }
});
