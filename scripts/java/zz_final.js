// zz_final.js (ours): writes down the final data of the running original after all scripts, conditions and Almost Unified: recipes, tags, loot tables -> kubejs/final/*.json
// Black-box: the game's own save form of what it has loaded, nothing of any mod's code. No declarations inside try blocks (KubeJS's engine refuses them).
const FRec = Java.loadClass('net.minecraft.world.item.crafting.Recipe')
const FOps = Java.loadClass('com.mojang.serialization.JsonOps')
const FObj = Java.loadClass('com.google.gson.JsonObject')
const FReg = Java.loadClass('net.minecraft.core.registries.BuiltInRegistries')
const FKeys = Java.loadClass('net.minecraft.core.registries.Registries')
const FLoot = Java.loadClass('net.minecraft.world.level.storage.loot.LootTable')
const FMap = Java.loadClass('net.minecraft.core.component.DataComponentMap')
const FGet = Java.loadClass('net.minecraft.world.level.EmptyBlockGetter')
const FPos = Java.loadClass('net.minecraft.core.BlockPos')
const FStack = Java.loadClass('net.minecraft.world.item.ItemStack')
const FAttr = Java.loadClass('net.minecraft.world.item.component.ItemAttributeModifiers')
const FDir = Java.loadClass('net.minecraft.core.Direction')
const FFood = Java.loadClass('net.minecraft.world.food.FoodProperties')
const FKind = {}
;['FallingBlock', 'ColoredFallingBlock', 'StairBlock', 'SlabBlock', 'WallBlock', 'FenceBlock', 'FenceGateBlock', 'IronBarsBlock', 'CarpetBlock', 'WoolCarpetBlock', 'TorchBlock', 'WallTorchBlock', 'RedstoneTorchBlock', 'RedstoneWallTorchBlock', 'TrapDoorBlock', 'DoorBlock', 'ButtonBlock', 'PressurePlateBlock', 'WeightedPressurePlateBlock', 'LeavesBlock', 'FlowerBlock', 'MushroomBlock', 'TallGrassBlock', 'DoublePlantBlock', 'BushBlock', 'CropBlock', 'SaplingBlock', 'RootsBlock', 'NetherSproutsBlock', 'FungusBlock', 'HugeMushroomBlock', 'HalfTransparentBlock', 'TransparentBlock', 'TintedGlassBlock', 'IceBlock', 'LanternBlock', 'ChainBlock', 'LadderBlock', 'VineBlock', 'GrowingPlantBlock', 'SnowLayerBlock', 'GrassBlock', 'SpreadingSnowyDirtBlock', 'MyceliumBlock', 'NyliumBlock', 'PoweredBlock', 'RedstoneLampBlock', 'TntBlock', 'GlazedTerracottaBlock', 'BarrelBlock', 'BaseEntityBlock', 'RotatedPillarBlock', 'HorizontalDirectionalBlock', 'DirectionalBlock', 'CarvedPumpkinBlock', 'PumpkinBlock', 'MagmaBlock', 'SoulSandBlock', 'SlimeBlock', 'HoneyBlock', 'SpongeBlock', 'WebBlock', 'CactusBlock', 'SugarCaneBlock', 'BambooStalkBlock', 'WaterlilyBlock', 'PointedDripstoneBlock', 'AmethystClusterBlock', 'AmethystBlock', 'CandleBlock', 'CakeBlock', 'FlowerPotBlock', 'LiquidBlock', 'SeaPickleBlock', 'KelpBlock', 'RodBlock', 'ConcretePowderBlock', 'DropExperienceBlock', 'RedStoneOreBlock', 'StandingSignBlock', 'WallSignBlock', 'CeilingHangingSignBlock', 'WallHangingSignBlock', 'BannerBlock', 'WallBannerBlock', 'BedBlock', 'CampfireBlock', 'BeehiveBlock', 'ChestBlock', 'CraftingTableBlock'].forEach(n => { try { FKind[n] = Java.loadClass('net.minecraft.world.level.block.' + n) } catch (x) { console.info(`FINAL no kind ${n}`) } })
let finalDone = false
// ids of the registries, every item's own components and fuel value, every block's hardness, blast resistance, light, friction and speed
const finalFacts = (ops) => {
  const ids = {}, items = new FObj(), bad = {}, blocks = {}
  ;[['item', FReg.ITEM], ['block', FReg.BLOCK], ['fluid', FReg.FLUID], ['entity_type', FReg.ENTITY_TYPE], ['mob_effect', FReg.MOB_EFFECT], ['potion', FReg.POTION], ['recipe_type', FReg.RECIPE_TYPE], ['menu', FReg.MENU], ['block_entity_type', FReg.BLOCK_ENTITY_TYPE], ['sound_event', FReg.SOUND_EVENT], ['particle_type', FReg.PARTICLE_TYPE], ['data_component_type', FReg.DATA_COMPONENT_TYPE]].forEach(p => {
    const l = []; p[1].keySet().forEach(k => { l.push(`${k}`) }); ids[p[0]] = l
  })
  JsonIO.write('kubejs/final/ids.json', ids)
  FReg.ITEM.entrySet().forEach(e => {
    const id = `${e.getKey().location()}`; let r = null, o = new FObj(), st = null, fd = null
    try { r = FMap.CODEC.encodeStart(ops, e.getValue().components()); if (r.error().isPresent()) bad[id] = `${r.error().get().message()}`.slice(0, 200); else o.add('components', r.getOrThrow()) } catch (x) { bad[id] = `!${x}`.slice(0, 200) }
    try { o.addProperty('burn', `${new FStack(e.getValue()).getBurnTime(null)}`) } catch (x) { bad[id + ' burn'] = `!${x}`.slice(0, 120) }
    // what a real stack answers (1.21.1 items may compute it instead of storing it)
    try { st = new FStack(e.getValue()); o.addProperty('max_stack', `${st.getMaxStackSize()}`); o.addProperty('max_damage', `${st.getMaxDamage()}`); o.addProperty('rarity', `${st.getRarity()}`) } catch (x) { bad[id + ' stack'] = `!${x}`.slice(0, 120) }
    try { o.addProperty('enchant', `${e.getValue().getEnchantmentValue(new FStack(e.getValue()))}`) } catch (x) { bad[id + ' enchant'] = `!${x}`.slice(0, 120) }
    try { r = FAttr.CODEC.encodeStart(ops, new FStack(e.getValue()).getAttributeModifiers()); if (r.error().isPresent()) bad[id + ' attr'] = `${r.error().get().message()}`.slice(0, 200); else o.add('attributes', r.getOrThrow()) } catch (x) { bad[id + ' attr'] = `!${x}`.slice(0, 120) }
    try { fd = new FStack(e.getValue()).getFoodProperties(null); if (fd) { r = FFood.DIRECT_CODEC.encodeStart(ops, fd); if (!r.error().isPresent()) o.add('food', r.getOrThrow()) } } catch (x) { bad[id + ' food'] = `!${x}`.slice(0, 120) }
    items.add(id, o)
  })
  JsonIO.write('kubejs/final/items.json', items); JsonIO.write('kubejs/final/items_bad.json', bad)
  FReg.BLOCK.entrySet().forEach(e => {
    const id = `${e.getKey().location()}`, b = e.getValue(); let s = b.defaultBlockState(), o = {}, sd = null, seen = null, bx = null
    try { o.hard = Number(s.getDestroySpeed(FGet.INSTANCE, FPos.ZERO)) } catch (x) { o.hard = null }
    try { o.blast = Number(b.getExplosionResistance()) } catch (x) { o.blast = null }
    try { o.light = Number(s.getLightEmission()) } catch (x) { o.light = null }
    try { o.friction = Number(b.getFriction()); o.speed = Number(b.getSpeedFactor()); o.jump = Number(b.getJumpFactor()) } catch (x) { o.friction = null }
    try { o.tool = !!s.requiresCorrectToolForDrops(); o.air = !!s.isAir(); o.solid = !!s.canOcclude(); o.piston = `${s.getPistonPushReaction()}`; o.entity = !!s.hasBlockEntity() } catch (x) { o.tool = null }
    bx = []; b.getStateDefinition().getProperties().forEach(q => { seen = []; q.getPossibleValues().forEach(y => { seen.push(`${y}`) }); bx.push([`${q.getName()}`, seen]) }); o.states = bx; o.start = `${s}`
    try { sd = s.getSoundType(); o.sounds = [sd.getBreakSound(), sd.getStepSound(), sd.getPlaceSound(), sd.getHitSound(), sd.getFallSound()].map(q => `${q.getLocation()}`); o.sound_level = [Number(sd.getVolume()), Number(sd.getPitch())] } catch (x) { o.sounds = null }
    try { o.map = Number(b.defaultMapColor().id) } catch (x) { o.map = null }
    try { o.instrument = `${s.instrument()}`; o.lava = !!s.ignitedByLava(); o.replaceable = !!s.canBeReplaced(); o.ticks = !!s.isRandomlyTicking() } catch (x) { o.instrument = null }
    try { o.conducts = !!s.isRedstoneConductor(FGet.INSTANCE, FPos.ZERO); o.fire = [Number(s.getFlammability(FGet.INSTANCE, FPos.ZERO, FDir.NORTH)), Number(s.getFireSpreadSpeed(FGet.INSTANCE, FPos.ZERO, FDir.NORTH))] } catch (x) { o.fire = null }
    try { seen = {}; bx = []; b.getStateDefinition().getPossibleStates().forEach(q => { sd = Number(q.getLightEmission()); seen[sd] = 1; bx.push([`${q}`, sd]) }); if (Object.keys(seen).length > 1) o.lights = bx } catch (x) { o.lights = null }
    try { bx = []; s.getShape(FGet.INSTANCE, FPos.ZERO).toAabbs().forEach(q => { bx.push([Number(q.minX), Number(q.minY), Number(q.minZ), Number(q.maxX), Number(q.maxY), Number(q.maxZ)]) }); o.shape = bx } catch (x) { o.shape = null }
    try { bx = []; s.getCollisionShape(FGet.INSTANCE, FPos.ZERO).toAabbs().forEach(q => { bx.push([Number(q.minX), Number(q.minY), Number(q.minZ), Number(q.maxX), Number(q.maxY), Number(q.maxZ)]) }); o.collide = bx } catch (x) { o.collide = null }
    try { bx = []; Object.keys(FKind).forEach(n => { if (b instanceof FKind[n]) bx.push(n) }); o.kind = bx } catch (x) { o.kind = null }
    blocks[id] = o
  })
  JsonIO.write('kubejs/final/blocks.json', blocks)
  // outline and collision of every state: the distinct shapes once (l), then per state 'a=b,c=d|outline|collision' joined by ;
  const shapes = {}
  FReg.BLOCK.entrySet().forEach(e => {
    const id = `${e.getKey().location()}`; let l = [], at = {}, of = [], n = 0, sts = null, a = '', b = '', t = ''
    sts = e.getValue().getStateDefinition().getPossibleStates()
    if (sts.size() > 5000) { shapes[id] = null; return }
    try {
      sts.forEach(q => {
        a = `${q.getShape(FGet.INSTANCE, FPos.ZERO).toAabbs()}`; b = `${q.getCollisionShape(FGet.INSTANCE, FPos.ZERO).toAabbs()}`
        if (at[a] === undefined) { at[a] = l.length; l.push(a) }
        if (at[b] === undefined) { at[b] = l.length; l.push(b) }
        t = `${q}`; n = t.indexOf('['); of.push(`${n < 0 ? '' : t.substring(n + 1, t.length - 1)}|${at[a]}|${at[b]}`)
      })
      shapes[id] = { l: l, of: of.join(';') }
    } catch (x) { shapes[id] = null }
  })
  JsonIO.write('kubejs/final/shapes.json', shapes)
  console.info(`FINAL facts items ${items.size()} bad ${Object.keys(bad).length} blocks ${Object.keys(blocks).length}`)
}
const finalWrite = (kind, list, enc) => {
  let out = new FObj(), n = 0, part = 0, bad = {}, x = null
  for (let i = 0; i < list.length; i++) {
    try { x = enc(list[i].v); if (x.error().isPresent()) { bad[list[i].k] = `${x.error().get().message()}`.slice(0, 200) } else { out.add(list[i].k, x.getOrThrow()); n++ } } catch (e) { bad[list[i].k] = `!${e}`.slice(0, 200) }
    if (n >= 5000) { JsonIO.write(`kubejs/final/${kind}_${part}.json`, out); part++; n = 0; out = new FObj() }
  }
  JsonIO.write(`kubejs/final/${kind}_${part}.json`, out); JsonIO.write(`kubejs/final/${kind}_bad.json`, bad)
  console.info(`FINAL ${kind} ${list.length} read, ${Object.keys(bad).length} not writable`)
}
const finalAll = server => {
  const ops = server.registryAccess().createSerializationContext(FOps.INSTANCE), rec = [], loot = []
  server.getRecipeManager().getRecipes().forEach(h => { rec.push({ k: `${h.id()}`, v: h.value() }) })
  finalWrite('recipes', rec, v => FRec.CODEC.encodeStart(ops, v))
  const tags = {}
  ;[['item', FReg.ITEM], ['block', FReg.BLOCK], ['fluid', FReg.FLUID], ['entity_type', FReg.ENTITY_TYPE]].forEach(p => {
    const o = {}
    p[1].getTags().forEach(t => { const l = []; t.getSecond().forEach(h => { l.push(`${h.unwrapKey().get().location()}`) }); o[`${t.getFirst().location()}`] = l })
    tags[p[0]] = o; console.info(`FINAL tags ${p[0]} ${Object.keys(o).length}`)
  })
  JsonIO.write('kubejs/final/tags.json', tags)
  server.reloadableRegistries().get().registryOrThrow(FKeys.LOOT_TABLE).entrySet().forEach(e => { loot.push({ k: `${e.getKey().location()}`, v: e.getValue() }) })
  finalWrite('loot', loot, v => FLoot.DIRECT_CODEC.encodeStart(ops, v))
}
ServerEvents.tick(event => {
  if (finalDone) return
  finalDone = true
  try { finalAll(event.server) } catch (e) { console.error(`FINAL failed ${e}`) }
  try { finalFacts(event.server.registryAccess().createSerializationContext(FOps.INSTANCE)) } catch (e) { console.error(`FINAL facts failed ${e}`) }
  console.info('FINAL done')
})
