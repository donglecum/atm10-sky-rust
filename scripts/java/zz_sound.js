// Client script: logs every sound the original plays (name, place, volume, pitch, looping): kubejs/client_scripts/
NativeEvents.onEvent('net.neoforged.neoforge.client.event.sound.PlaySoundEvent', e => {
  let s = e.originalSound; if (!s) return
  let v = '', p = ''; try { v = s.volume; p = s.pitch } catch (x) { v = '?' }
  console.info('SOUND ' + e.name + ' at ' + s.x + ',' + s.y + ',' + s.z + ' vol ' + v + ' pitch ' + p + ' loop ' + s.looping + ' ' + s)
})
