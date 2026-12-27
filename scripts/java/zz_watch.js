// Watches a box in the running original and logs every change with its tick; and the saved data of one block, every n ticks.
// "all":true logs the saved data of every block entity in the box every n ticks.
// Start: write kubejs/watch.json {"n":1,"from":[x,y,z],"to":[x,y,z],"data":[x,y,z],"every":20}; stop: {"n":2}
let W = null, WN = -1, WT = 0, WSEEN = {}
ServerEvents.tick(event => {
  if (event.server.tickCount % 5 == 0) {
    let j = JsonIO.read('kubejs/watch.json')
    if (j && Number(j.n) != WN) { WN = Number(j.n); W = j.from ? j : null; WT = 0; WSEEN = {}; console.info('WATCH ' + (W ? 'start' : 'stop')) }
  }
  if (!W) return
  WT++
  let l = event.server.overworld(), f = W.from, t = W.to, out = []
  for (let y = Number(f[1]); y <= Number(t[1]); y++) for (let z = Number(f[2]); z <= Number(t[2]); z++) for (let x = Number(f[0]); x <= Number(t[0]); x++) {
    let s = '' + l.getBlock(x, y, z).blockState, k = (x - f[0]) + ',' + (y - f[1]) + ',' + (z - f[2])
    if (WSEEN[k] != s) { if (WSEEN[k] !== undefined || s.indexOf('air') < 0) out.push(k + '=' + s.replace('Block{', '').replace('}', '')); WSEEN[k] = s }
  }
  if (out.length) console.info('WATCH ' + WT + ' ' + out.join(' '))
  if (W.all && WT % Number(W.every || 20) == 0) for (let y = Number(f[1]); y <= Number(t[1]); y++) for (let z = Number(f[2]); z <= Number(t[2]); z++) for (let x = Number(f[0]); x <= Number(t[0]); x++) {
    let b = l.getBlock(x, y, z), d = b.entityData; if (d) console.info('WALL ' + WT + ' ' + (x - f[0]) + ',' + (y - f[1]) + ',' + (z - f[2]) + ' ' + b.entityId + ' ' + d)
  }
  if (W.data && WT % Number(W.every || 20) == 0) { let b = l.getBlock(W.data[0], W.data[1], W.data[2]); console.info('WDATA ' + WT + ' ' + b.entityData) }
})
