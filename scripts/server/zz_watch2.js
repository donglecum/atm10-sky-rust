// Watches several boxes in any dimension: kubejs/watch2.json {"n":1,"boxes":[{"name":"a","dim":"minecraft:the_end","from":[x,y,z],"to":[x,y,z],"every":0}]}; logs every changed block (W2) and, with "every", saved data (W2D)
let W2 = null, W2N = -1, W2T = 0, W2SEEN = {}
ServerEvents.tick(event => {
  if (event.server.tickCount % 5 == 0) {
    let j = JsonIO.read('kubejs/watch2.json')
    if (j && Number(j.n) != W2N) { W2N = Number(j.n); W2 = j.boxes ? j : null; W2T = 0; W2SEEN = {}; console.info('W2 ' + (W2 ? 'start' : 'stop')) }
  }
  if (!W2) return
  W2T++
  W2.boxes.forEach(B => {
    let l = event.server.getLevel(B.dim), f = B.from, t = B.to, out = []
    for (let y = Number(f[1]); y <= Number(t[1]); y++) for (let z = Number(f[2]); z <= Number(t[2]); z++) for (let x = Number(f[0]); x <= Number(t[0]); x++) {
      let b = l.getBlock(x, y, z), s = '' + b.blockState, k = (x - f[0]) + ',' + (y - f[1]) + ',' + (z - f[2]), kk = B.name + k
      if (W2SEEN[kk] != s) { if (W2SEEN[kk] !== undefined || s.indexOf('air') < 0) out.push(k + '=' + s.replace('Block{', '').replace('}', '')); W2SEEN[kk] = s }
      if (Number(B.every) > 0 && W2T % Number(B.every) == 0) { let d = b.entityData; if (d) console.info('W2D ' + B.name + ' ' + W2T + ' ' + k + ' ' + d) }
    }
    if (out.length) console.info('W2 ' + B.name + ' ' + W2T + ' ' + out.join(' '))
  })
})
