// Sound for Walk mode, all made in code: wind, crickets towards evening, footsteps and a chime. No sound files.
// Nothing is made until start() runs inside a click or key press, as browsers require.

const PENTA = [261.6, 293.7, 329.6, 392, 440, 523.3, 587.3, 659.3];

export function createSound() {
  let ctx = null, master = null, all = 1, nature = 1, steps = 1, noise = null, wind = null, leaves = null, crickets = null, muted = (()=>{ try { return localStorage.getItem('twin.sound') === 'off'; } catch (e) { return false; } })(), t = 0;
  const bed = (type, freq, q, gain) => { const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = noise; s.loop = true; f.type = type; f.frequency.value = freq; f.Q.value = q; g.gain.value = gain; s.connect(f).connect(g).connect(master); s.start(); return g; };
  // a cricket is a short sine at its pitch, pulsed in chirps; a few at different pitches and sides make a field
  const cricket = (freq, rate, pulses, gap, out) => { const sr = ctx.sampleRate, b = ctx.createBuffer(1, Math.floor(sr * 2.4), sr), d = b.getChannelData(0);
    for (let i = 0; i < d.length; i++) { const tt = i / sr, ct = tt % gap, ph = (ct * rate) % 1; d[i] = ct < pulses / rate ? Math.sin(6.2832 * freq * tt) * Math.sin(Math.PI * ph) ** 2 : 0; }
    const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; s.connect(out); s.start(); };
  return {
    get on() { return !!ctx; }, get muted() { return muted; },
    start() {
      if (ctx) return; const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
      try {
        ctx = new AC(); master = ctx.createGain(); master.gain.value = muted ? 0 : .6 * all; master.connect(ctx.destination);
        const sr = ctx.sampleRate; noise = ctx.createBuffer(1, sr * 3, sr); const n = noise.getChannelData(0); for (let i = 0; i < n.length; i++) n[i] = Math.random() * 2 - 1;
        wind = bed('lowpass', 360, .5, .05); leaves = bed('highpass', 5200, .3, .005);
        crickets = ctx.createGain(); crickets.gain.value = 0; crickets.connect(master);
        for (const [f, r, p, g, pan] of [[4300, 32, 9, .8, -.6], [4750, 28, 7, .6, .6], [3900, 36, 12, 1.2, .1]]) {
          const v = ctx.createGain(); v.gain.value = .014; if (ctx.createStereoPanner) { const s = ctx.createStereoPanner(); s.pan.value = pan; v.connect(s).connect(crickets); } else v.connect(crickets);
          cricket(f, r, p, g, v);
        }
      } catch { ctx = null; }
    },
    setMuted(m) { muted = m; try { localStorage.setItem('twin.sound', m ? 'off' : 'on'); } catch (e) {} if (master) master.gain.value = m ? 0 : .6 * all; },
    /** How loud everything, the wind and leaves, and the steps are: 0 to 1 each (the menu's Settings). */
    setLevels(a = 1, b = 1, c = 1) { all = a; nature = b; steps = c; if (master) master.gain.value = muted ? 0 : .6 * all; },
    /** dusk 0 (midday) … 1 (evening): crickets come in as the light goes. Off the ground (flying) the bed fades out. */
    update(dt, dusk, on = true) {
      if (!ctx) return; t += dt; const a = on ? nature : 0;
      wind.gain.value = a * (.045 + .022 * Math.sin(t * .23) + .012 * Math.sin(t * .61)); leaves.gain.value = a * (.005 + .004 * Math.sin(t * .37 + 1));
      crickets.gain.value += (a * Math.max(0, Math.min(1, dusk)) - crickets.gain.value) * Math.min(1, dt);
    },
    /** One footstep: gravel crunches, grass brushes. */
    step(gravel, strength = 1) {
      if (!ctx || muted) return; const t0 = ctx.currentTime, s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(), [v, dur] = gravel ? [.11, .075] : [.045, .17];
      s.buffer = noise; f.type = gravel ? 'bandpass' : 'highpass'; f.frequency.value = gravel ? 800 + Math.random() * 500 : 2400; f.Q.value = .9;
      g.gain.setValueAtTime(Math.max(.0001, v * strength * steps), t0); g.gain.exponentialRampToValueAtTime(.0001, t0 + dur); s.connect(f).connect(g).connect(master); s.start(t0, Math.random() * 2.5, dur + .05);
    },
    /** A soft rising arpeggio for a discovery. */
    chime() {
      if (!ctx || muted) return;
      [0, 2, 4, 5, 7, 4].forEach((k, i) => { const t0 = ctx.currentTime + i * .16;
        [1, 2.01, 3.02].forEach((h, j) => { const o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.value = PENTA[k] * 2 * h;
          g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(.05 / (1 + j * 2.5), t0 + .012); g.gain.exponentialRampToValueAtTime(.0001, t0 + 3.2 / (1 + j * .6));
          o.connect(g).connect(master); o.start(t0); o.stop(t0 + 3.3); }); });
    },
  };
}
