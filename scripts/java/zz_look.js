// zz_look.js (ours, not ATM10's): black-box measuring in the Java reference game. Copied to atm10-java/kubejs/server_scripts/.
// /look place <id>  puts the block on the test stand   /look open  uses it with an empty hand
// /look dump <regex> measures every block with a block entity whose id matches, into kubejs/look/<namespace>.json
const LookHit = Java.loadClass('net.minecraft.world.phys.BlockHitResult')
const LookVec = Java.loadClass('net.minecraft.world.phys.Vec3')
const LookPos = Java.loadClass('net.minecraft.core.BlockPos')
const LookDir = Java.loadClass('net.minecraft.core.Direction')
const LookHand = Java.loadClass('net.minecraft.world.InteractionHand')
const LookReg = Java.loadClass('net.minecraft.core.registries.BuiltInRegistries')
const LookEntityBlock = Java.loadClass('net.minecraft.world.level.block.EntityBlock')
const LookCaps = Java.loadClass('net.neoforged.neoforge.capabilities.Capabilities')
const LookStack = Java.loadClass('net.minecraft.world.item.ItemStack')
const LX = 0, LY = 120, LZ = 0
const LookAt = () => new LookPos(LX, LY, LZ)
const lookPlace = (server, id) => {
  server.runCommandSilent(`execute in minecraft:overworld run setblock ${LX} ${LY} ${LZ} minecraft:air`)
  server.runCommandSilent(`execute in minecraft:overworld run setblock ${LX} ${LY} ${LZ} ${id}`)
}
const lookOpen = (player) => {
  const at = LookAt()
  const hit = new LookHit(new LookVec(LX + 0.5, LY + 0.5, LZ), LookDir.NORTH, at, false)
  return player.gameMode.useItemOn(player, player.level, LookStack.EMPTY, LookHand.MAIN_HAND, hit)
}
const lookMeasure = (player, id) => {
  const level = player.level, at = LookAt(), out = { id: `${id}` }
  const state = level.getBlockState(at)
  out.state = `${state}`
  const be = level.getBlockEntity(at)
  if (!be) return out
  out.block_entity = `${LookReg.BLOCK_ENTITY_TYPE.getKey(be.getType())}`
  const sides = { any: null, down: LookDir.DOWN, up: LookDir.UP, north: LookDir.NORTH, south: LookDir.SOUTH, west: LookDir.WEST, east: LookDir.EAST }
  // no declarations inside try blocks: KubeJS's engine refuses them
  let e = null, f = null, h = null, menu = null, slots = null, s = null, i = 0, n = 0, l = null, side = null, own = [], inv = []
  Object.keys(sides).forEach(name => {
    side = sides[name]
    try { e = level.getCapability(LookCaps.EnergyStorage.BLOCK, at, side)
      if (e) (out.energy = out.energy || {})[name] = { max: Number(e.getMaxEnergyStored()), takes: !!e.canReceive(), gives: !!e.canExtract(), take_1_tick: Number(e.receiveEnergy(2147483647, true)) } } catch (x) { out.energy_error = `${x}` }
    try { f = level.getCapability(LookCaps.FluidHandler.BLOCK, at, side)
      if (f) { l = []; for (i = 0; i < f.getTanks(); i++) l.push(Number(f.getTankCapacity(i))); (out.fluid = out.fluid || {})[name] = l } } catch (x) { out.fluid_error = `${x}` }
    try { h = level.getCapability(LookCaps.ItemHandler.BLOCK, at, side)
      if (h) { n = Number(h.getSlots()); l = []; for (i = 0; i < Math.min(n, 64); i++) l.push(Number(h.getSlotLimit(i))); (out.items = out.items || {})[name] = { slots: n, limits: l } } } catch (x) { out.items_error = `${x}` }
  })
  return out
}
const lookMenu = (player, id) => {
  const out = { menu: null }; let own = [], inv = [], i = 0, s = null, slots = null
  const menu = player.containerMenu
  if (!menu || menu === player.inventoryMenu) return out
  try { out.menu = `${LookReg.MENU.getKey(menu.getType())}` } catch (x) { out.menu = `${menu}`.split('@')[0].split('.').pop() }
  slots = menu.slots
  for (i = 0; i < slots.size(); i++) { s = slots.get(i); (s.container == player.inventory ? inv : own).push([Number(s.x), Number(s.y)]) }
  out.slots = own; out.player_slots = inv.length ? [inv[0], inv[inv.length - 1], inv.length] : []
  return out
}
// placed, measured and removed within one tick: blocks that crash the game when they tick or are drawn never get the chance
const lookNext = (server, job) => {
  const id = job.ids[job.next], ns = id.split(':')[0], before = job.next > 0 ? job.ids[job.next - 1].split(':')[0] : ns
  if (before != ns) JsonIO.write(`kubejs/look/${before}.json`, job.out[before])
  job.next++; job.out[ns] = job.out[ns] || {}
  console.info(`LOOK ${job.next} ${id}`)
  try { lookPlace(server, id); job.out[ns][id] = lookMeasure(job.player, id) } catch (x) { job.out[ns][id] = { id: id, error: `${x}` } }
  server.runCommandSilent(`execute in minecraft:overworld run setblock ${LX} ${LY} ${LZ} minecraft:air`)
}
let lookJob = null, lookShoot = null
ServerEvents.commandRegistry(event => {
  const { commands: C, arguments: A } = event
  event.register(C.literal('look').requires(s => s.hasPermission(2))
    .then(C.literal('stand').executes(c => {
      const s = c.source.server
      ;['gamerule doDaylightCycle false', 'gamerule doWeatherCycle false', 'gamerule doMobSpawning false', 'time set 6000', 'weather clear', `fill ${LX - 6} ${LY - 1} ${LZ - 6} ${LX + 6} ${LY - 1} ${LZ + 6} minecraft:smooth_stone`,
        `fill ${LX - 6} ${LY} ${LZ - 6} ${LX + 6} ${LY + 5} ${LZ + 6} minecraft:air`].forEach(x => s.runCommandSilent(`execute in minecraft:overworld run ${x}`)); return 1 }))
    .then(C.literal('place').then(C.argument('id', A.GREEDY_STRING.create(event)).executes(c => { lookPlace(c.source.server, A.GREEDY_STRING.getResult(c, 'id')); return 1 })))
    .then(C.literal('open').executes(c => { lookOpen(c.source.player); return 1 }))
    .then(C.literal('dump').then(C.argument('re', A.GREEDY_STRING.create(event)).executes(c => {
      const re = new RegExp(A.GREEDY_STRING.getResult(c, 're')), ids = [], have = {}
      // a mod measured in an earlier run (a crash in between) is not measured again
      const done = ns => { if (have[ns] === undefined) have[ns] = JsonIO.read(`kubejs/look/${ns}.json`) != null; return have[ns] }
      LookReg.BLOCK.keySet().forEach(k => { const id = `${k}`; if (re.test(id) && !done(id.split(':')[0]) && !/^minecraft:|^(bibliocraft|chipped|rechiseled\w*|handcrafted):|debug|_gen$|spawner|portal|copycat|chaos|display_stand|test_|grave|tomb/.test(id) && LookReg.BLOCK.get(k) instanceof LookEntityBlock) ids.push(id) })
      ids.sort(); lookJob = { ids: ids, next: 0, out: {}, player: c.source.player, placed: false }
      c.source.player.tell(`look: ${ids.length} blocks`); return 1 })))
    .then(C.literal('stop').executes(c => { lookJob = null; lookShoot = null; return 1 }))
    // /look shoot: shows the blocks of kubejs/look_list.json one after the other and logs when a picture can be taken (jv-look takes them)
    .then(C.literal('shoot').executes(c => {
      const ids = []; JsonIO.read('kubejs/look_list.json').ids.forEach(x => ids.push(`${x}`))
      lookShoot = { ids: ids, next: 0, t: 0, n: 0, wait: false, waited: 0, player: c.source.player }; console.info(`LOOKSHOOT ${ids.length}`); return 1 })))
})
const player0 = event => event.server.playerList.players.get(0)
// one step after the other; after each `SHOT ... <n>` it stands still until the camera answers (kubejs/look_ack.json {"n": <n>}), because the log reaches it late
const lookAcked = j => { let a = null; try { a = JsonIO.read('kubejs/look_ack.json') } catch (x) { } return (a && Number(a.n) == j.n) || ++j.waited > 400 }
const lookSay = (j, what, id, more) => { j.n++; j.waited = 0; j.wait = true; JsonIO.write('kubejs/look_now.json', { n: j.n, what: what, id: id, more: more }) }
const lookThere = event => `${LookReg.BLOCK.getKey(player0(event).level.getBlockState(LookAt()).getBlock())}`
ServerEvents.tick(event => {
  if (!lookShoot) return
  const j = lookShoot, id = j.ids[j.next]
  if (!id) { if (!j.end) { j.end = true; lookSay(j, 'done', '-', ''); return } lookShoot = null; lookPlace(event.server, 'minecraft:air'); return }
  if (j.wait) { if (!lookAcked(j)) return; j.wait = false }
  j.t++
  try {
    if (j.t == 1) lookPlace(event.server, id)
    if (j.t == 9 && lookThere(event) != id) { lookSay(j, 'blocked', id, lookThere(event)); j.skip = true }
    if (j.t == 10 && j.skip) { j.skip = false; j.t = 0; j.next++; return }
    if (j.t == 12) lookSay(j, 'world', id, '')
    if (j.t == 13) { lookOpen(j.player); j.menu = j.player.containerMenu !== j.player.inventoryMenu }
    if (j.t == 17) lookSay(j, 'move', id, '')
    if (j.t == 22) JsonIO.write('kubejs/look_slots.json', { id: id, menu: lookMenu(j.player, id) })
    if (j.t == 26) lookSay(j, 'menu', id, `${j.menu}`)
    if (j.t == 27) j.player.closeMenu()
  } catch (x) { console.info(`LOOK error ${id} ${x}`) }
  if (j.t >= 31) { j.t = 0; j.next++ }
})
ServerEvents.tick(event => {
  if (!lookJob) return
  const job = lookJob
  if (job.next >= job.ids.length) {
    Object.keys(job.out).forEach(ns => JsonIO.write(`kubejs/look/${ns}.json`, job.out[ns]))
    console.info(`LOOK DONE ${job.ids.length}`); job.player.tell('look: done'); lookJob = null; return
  }
  lookNext(event.server, job); if (job.next < job.ids.length) lookNext(event.server, job)
})
// commands from a file (jv-c), so nothing has to be typed: kubejs/look_do.json {"n": <changes each time>, "cmd": "look shoot ..."}
let lookSeen = -1, lookClock = 0
ServerEvents.tick(event => {
  if (++lookClock % 20) return
  let todo = null
  try { todo = JsonIO.read('kubejs/look_do.json') } catch (x) { return }
  if (!todo || Number(todo.n) == lookSeen) return
  lookSeen = Number(todo.n)
  if (event.server.playerList.players.size() == 0) { lookSeen = -1; return }
  const player = event.server.playerList.players.get(0)
  console.info(`LOOKDO ${todo.cmd}`)
  event.server.runCommandSilent(`execute as ${player.username} at @s run ${todo.cmd}`)
})
