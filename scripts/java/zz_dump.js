// zz_dump.js (ours): writes down what the running original says about every item, block and creature. /lookall items|blocks|mobs -> kubejs/dump/<kind>_<n>.json
// Black-box: only what a player can read off tooltips, F3 and by using things. No declarations inside try blocks (KubeJS's engine refuses them).
const DReg = Java.loadClass('net.minecraft.core.registries.BuiltInRegistries')
const DStack = Java.loadClass('net.minecraft.world.item.ItemStack')
const DComp = Java.loadClass('net.minecraft.core.component.DataComponents')
const DCtx = Java.loadClass('net.minecraft.world.item.Item$TooltipContext')
const DFlag = Java.loadClass('net.minecraft.world.item.TooltipFlag')
const DZero = Java.loadClass('net.minecraft.core.BlockPos').ZERO
const DGetter = Java.loadClass('net.minecraft.world.level.EmptyBlockGetter').INSTANCE
const DAttr = Java.loadClass('net.minecraft.world.entity.ai.attributes.DefaultAttributes')
const DCaps = Java.loadClass('net.neoforged.neoforge.capabilities.Capabilities')
const DPart = 4000
const dumpItem = (id, item, player) => {
  const o = {}; let s = new DStack(item), v = null, l = null, i = 0
  try { o.max = Number(s.getMaxStackSize()); v = Number(s.getMaxDamage()); if (v) o.damage = v } catch (x) { o.err = `${x}` }
  try { v = s.get(DComp.FOOD); if (v) o.food = { n: Number(v.nutrition()), s: Number(v.saturation()), a: !!v.canAlwaysEat(), t: Number(v.eatSeconds()), fx: `${v.effects()}` } } catch (x) { o.food = `${x}` }
  try { v = s.get(DComp.TOOL); if (v) o.tool = { speed: Number(v.defaultMiningSpeed()), dmg: Number(v.damagePerBlock()), rules: `${v.rules()}`.slice(0, 700) } } catch (x) { o.tool = `${x}` }
  try { l = []; v = s.getAttributeModifiers().modifiers(); for (i = 0; i < v.size(); i++) l.push(`${DReg.ATTRIBUTE.getKey(v.get(i).attribute().value())} ${v.get(i).modifier().amount()} ${v.get(i).modifier().operation()} ${v.get(i).slot()}`); if (l.length) o.attr = l } catch (x) { o.attr = `${x}` }
  try { v = Number(s.getBurnTime(null)); if (v > 0) o.burn = v } catch (x) { }
  try { v = Number(item.getEnchantmentValue(s)); if (v) o.ench = v } catch (x) { }
  try { v = `${s.getRarity()}`; if (v != 'COMMON') o.rarity = v } catch (x) { }
  try { if (s.has(DComp.FIRE_RESISTANT)) o.fire = true; if (s.hasFoil()) o.foil = true } catch (x) { }
  try { v = s.getCapability(DCaps.EnergyStorage.ITEM); if (v) o.fe = Number(v.getMaxEnergyStored()) } catch (x) { }
  try { v = s.getCapability(DCaps.FluidHandler.ITEM); if (v && v.getTanks()) o.mb = Number(v.getTankCapacity(0)) } catch (x) { }
  try { v = s.getTooltipLines(DCtx.of(player.level), player, DFlag.ADVANCED); l = []; for (i = 0; i < Math.min(v.size(), 24); i++) l.push(`${v.get(i).getString()}`); o.tip = l } catch (x) { o.tip = [`!${x}`.slice(0, 160)] }
  return o
}
const dumpBlock = (id, block) => {
  const o = {}, st = block.defaultBlockState()
  try { o.hard = Number(st.getDestroySpeed(DGetter, DZero)); o.blast = Number(block.getExplosionResistance()) } catch (x) { o.err = `${x}` }
  try { o.light = Number(st.getLightEmission()); o.tool = !!st.requiresCorrectToolForDrops(); o.occ = !!st.canOcclude(); o.solid = !!st.isSolid() } catch (x) { }
  try { o.push = `${st.getPistonPushReaction()}`; o.replace = !!st.canBeReplaced(); o.ticks = !!st.isRandomlyTicking(); o.fire = !!st.ignitedByLava() } catch (x) { }
  try { o.sound = `${st.getSoundType().getBreakSound().getLocation()}`; o.slip = Number(block.getFriction()); o.speed = Number(block.getSpeedFactor()); o.jump = Number(block.getJumpFactor()) } catch (x) { }
  try { o.shape = `${st.getShape(DGetter, DZero).toAabbs()}`.replace(/AABB/g, ''); o.coll = `${st.getCollisionShape(DGetter, DZero).toAabbs()}`.replace(/AABB/g, ''); if (o.coll == o.shape) delete o.coll } catch (x) { }
  o.state = `${st}`
  return o
}
const dumpMob = (id, type) => {
  const o = {}; let v = null, a = null
  try { v = type.getDimensions(); o.w = Number(v.width()); o.h = Number(v.height()); o.cat = `${type.getCategory()}`; o.fire = !!type.fireImmune(); o.track = Number(type.clientTrackingRange()) } catch (x) { o.err = `${x}` }
  try { if (DAttr.hasSupplier(type)) { v = DAttr.getSupplier(type); o.attr = {}; DReg.ATTRIBUTE.holders().forEach(h => { if (v.hasAttribute(h)) o.attr[`${h.key().location()}`] = Number(v.getBaseValue(h)) }) } } catch (x) { o.attr = `${x}` }
  return o
}
let dumpJob = null
ServerEvents.commandRegistry(event => {
  const { commands: Cmd, arguments: Arg } = event
  event.register(Cmd.literal('lookall').requires(s => s.hasPermission(2)).then(Cmd.argument('kind', Arg.STRING.create(event)).executes(ctx => {
    const kind = Arg.STRING.getResult(ctx, 'kind'), reg = kind == 'items' ? DReg.ITEM : kind == 'blocks' ? DReg.BLOCK : DReg.ENTITY_TYPE, ids = []
    reg.keySet().forEach(k => ids.push(`${k}`)); ids.sort()
    dumpJob = { kind: kind, reg: reg, ids: ids, at: 0, out: {}, part: 0, player: ctx.source.player }
    console.info(`DUMP ${kind} ${ids.length}`); return 1
  })))
})
const DRL = Java.loadClass('net.minecraft.resources.ResourceLocation')
ServerEvents.tick(event => {
  if (!dumpJob) return
  const j = dumpJob, end = Math.min(j.at + 150, j.ids.length); let id = null, x = null
  for (; j.at < end; j.at++) { id = j.ids[j.at]; x = j.reg.get(DRL.parse(id)); j.out[id] = j.kind == 'items' ? dumpItem(id, x, j.player) : j.kind == 'blocks' ? dumpBlock(id, x) : dumpMob(id, x) }
  if (j.at >= j.ids.length || Object.keys(j.out).length >= DPart) { JsonIO.write(`kubejs/dump/${j.kind}_${j.part}.json`, j.out); j.part++; j.out = {} }
  if (j.at >= j.ids.length) { console.info(`DUMP done ${j.kind} ${j.part}`); dumpJob = null }
})
