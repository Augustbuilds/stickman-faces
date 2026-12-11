"""Standup v4 audio (regenerated for the new act 2 / act 3 timing; v2 mix is no longer used):
(v2 notes)  brand music (time-warped during the clock spin) + brand sfx (tap, swoosh, chime, boom, thud) + small synth foley. No voice.
v2: the 'wah' murmur is gone entirely; Gilt's endless talk is now the room tone: a muffled low drone (through-the-wall hum) + the clock tick +
marker-pen squeaks as the board fills. Each bolt: crouch creak, launch whoosh + dust pop, fast footsteps, door slam."""
import subprocess, wave, random
import numpy as np
import engine as E
import story_standup_v4 as st
SR = 44100
def audio(path):
    import render_standup_v4 as R
    place, click, thump, pop_snd, boing, whir = R.place, R.click, R.thump, R.pop_snd, R.boing, R.whir
    n = int(SR * st.DUR); sfx = np.zeros(n); tvec = np.arange(n) / SR
    def play(name, at, gain):
        sig = E.sfx(name); _, _, _, early, g = E.SFX_SPEC[name]; place(sfx, sig, at - early, gain * g)
    rng = np.random.default_rng(3); r = random.Random(4)
    clicks = [click(k) for k in range(12)]
    def tone(f0, f1, dur, dec=None, harm=0.3):
        m = int(dur * SR); tt = np.arange(m) / SR; f = f0 + (f1 - f0) * tt / dur; ph = 2 * np.pi * np.cumsum(f) / SR
        s = np.sin(ph) + harm * np.sin(2 * ph); env = np.exp(-tt / dec) if dec else np.clip(tt / 0.01, 0, 1) * np.clip((dur - tt) / 0.03, 0, 1)
        s *= env; return s / np.abs(s).max()
    def noise(dur, lp=8, hp=False):
        m = int(dur * SR); x = rng.standard_normal(m); x = np.convolve(x, np.ones(lp) / lp, 'same')
        if hp: x = x - np.convolve(x, np.ones(30) / 30, 'same')
        return x / np.abs(x).max()
    def drone(t0, t1, gain):
        """muffled low drone: 98/147 Hz hum, heavily low-passed, slow wobble (a meeting heard through a wall), no syllables"""
        m = int((t1 - t0) * SR); tt = np.arange(m) / SR
        x = np.sin(2 * np.pi * 98 * tt) + 0.6 * np.sin(2 * np.pi * 147 * tt + 0.7) + 0.25 * np.sin(2 * np.pi * 196 * tt + 1.3)
        x += 0.35 * np.convolve(rng.standard_normal(m), np.ones(220) / 220, 'same') * 8
        k = 600; x = np.convolve(x, np.ones(k) / k, 'same') * 3.2 + 0.25 * x            # muffle
        am = 0.72 + 0.18 * np.sin(2 * np.pi * 0.9 * tt + 0.4) + 0.10 * np.sin(2 * np.pi * 2.3 * tt)
        env = np.clip(tt / 0.25, 0, 1) * np.clip((t1 - t0 - tt) / 0.25, 0, 1)
        x = x * am * env; place(sfx, x / max(1e-9, np.abs(x).max()), t0, gain)
    def squeak(at, gain, dur=None):
        """marker-pen squeak: a short wobbly 1.6-2.6 kHz chirp with a breathy edge"""
        dur = dur or r.uniform(0.12, 0.22); m = int(dur * SR); tt = np.arange(m) / SR
        f = r.uniform(1600, 2100) + 500 * np.sin(np.pi * tt / dur) + 90 * np.sin(2 * np.pi * 38 * tt)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.7 + 0.3 * noise(dur, 2)) * np.hanning(m) ** 0.6
        place(sfx, x, at, gain)
    def typing(t0, t1, rate, gain):
        k = 0
        while t0 + k / rate < t1: place(sfx, r.choice(clicks), t0 + k / rate + r.uniform(-0.03, 0.03), gain * r.uniform(0.5, 1)); k += 1
    def ticks(t0, t1, gain):
        k = 0
        while t0 + k * 0.5 < t1: place(sfx, clicks[2 + k % 2], t0 + k * 0.5, gain); k += 1
    def heart(at, g=0.5): play('thud', at, g); play('thud', at + 0.2, g * 0.55)
    def poof_snd(at, g=1.0): play('whoosh', at - 0.06, 0.16 * g); place(sfx, pop_snd(int(at * 10)), at, 0.14 * g)
    # Act 1: the standup that never ends
    drone(0.0, st.T_ZIP + 0.15, 0.10); drone(st.T_ZIP, st.T_CLK, 0.045); drone(st.T_DUSK - 0.1, st.T_PIP + 0.1, 0.10); drone(st.T_PIP, st.P_IDEA, 0.035)
    ticks(0.25, st.T_ZIP, 0.10); ticks(st.T_CLK + 0.05, st.T_DUSK, 0.13); ticks(st.T_DUSK + 0.1, st.T_PIP, 0.10)
    for k in range(1, 16):                                     # a squeak each time a new scribble lands on the board (wide shots only)
        tk = k * st.T_PIP / 15
        if st.scene_set(tk) == 'room': squeak(tk - 0.12, 0.05); squeak(tk - 0.02, 0.04, 0.08)
    play('whoosh', st.Z_SLIP - 0.02, 0.1); play('thud', st.Z_SLIP + 0.11, 0.35); place(sfx, boing(0.45), st.Z_JOLT, 0.12)
    place(sfx, tone(520, 300, 0.5) * np.hanning(int(0.5 * SR)), st.Z_RELAPSE, 0.03)
    play('tap', st.B_LIFT + 0.05, 0.1); place(sfx, tone(500, 760, 0.18) * np.hanning(int(0.18 * SR)), st.B_EMPTY, 0.05)
    play('whoosh', st.B_FLIP - 0.02, 0.08)
    for k in range(4): place(sfx, clicks[5 + k], st.B_FLIP + 0.12 + k * 0.045, 0.12)
    place(sfx, tone(1500, 650, 0.09, 0.04), st.B_DROP + 0.4, 0.12)
    place(sfx, tone(392, 370, 0.3) * np.hanning(int(0.3 * SR)), st.B_SAD - 0.02, 0.05); place(sfx, tone(349, 300, 0.5) * np.hanning(int(0.5 * SR)), st.B_SAD + 0.33, 0.05)   # sad two-note sigh (plain tones, no wah)
    for k in range(10):
        tt = st.T_URV + 0.08 + k * 0.1
        if 7.88 <= tt < 8.04 or tt > 8.2: continue
        sc = noise(0.07, 3, True) * np.hanning(int(0.07 * SR)); place(sfx, sc, tt, 0.035)
    play('tap', 8.3, 0.12)
    place(sfx, whir(0.68, 200, 900), st.T_CLK + 0.03, 0.06); play('whoosh', st.T_DUSK - 0.18, 0.18); place(sfx, tone(1760, 1760, 0.5, 0.25), st.T_DUSK - 0.02, 0.05)
    # Act 2: Pip has an idea (v4): eyes pop + the heart races, scribbles, the sneak, the quiet slap, Gilt freezes, the note
    play('chime', st.P_IDEA, 0.3); place(sfx, pop_snd(11), st.P_IDEA, 0.16); place(sfx, tone(420, 1500, 0.13, 0.05), st.P_IDEA - 0.02, 0.05)
    for tb in st.hb_beats(st.P_IDEA - 0.25, st.T_INS + 0.3):                          # the heart speeds up (same clock as the picture)
        g = 0.52 if tb < st.P_IDEA + 0.6 else 0.36
        play('thud', tb, g); play('thud', tb + 0.2 / max(1.0, st.hb_rate(tb)), g * 0.5)
    drone(st.P_IDEA, st.T_SN, 0.03)
    place(sfx, noise(0.16, 4, True) * np.hanning(int(0.16 * SR)), st.P_PAD, 0.05)                                # pad lifted off the desk
    k = 0
    while st.P_W0 + k * 0.07 < st.P_W1:                                                                           # marker scribbling on the note
        sc = noise(0.06, 3, True) * np.hanning(int(0.06 * SR)); place(sfx, sc, st.P_W0 + k * 0.07 + r.uniform(0, 0.015), 0.04); k += 1
    for k in range(4): squeak(st.P_W0 + 0.12 + k * 0.22, 0.04, 0.09)
    place(sfx, noise(0.18, 2, True) * np.linspace(0.2, 1, int(0.18 * SR)) * np.hanning(int(0.18 * SR)) ** 0.4, st.P_PEEL, 0.07)   # peel
    n_in = st.T_SLAP - 0.2 - st.T_SN
    for k in range(int(n_in / 0.19)): place(sfx, clicks[(3 + k) % 12], st.T_SN + 0.1 + k * 0.19, 0.06); play('tap', st.T_SN + 0.1 + k * 0.19, 0.05)   # tiptoe steps
    drone(st.T_SN - 0.1, st.G_TAKE + 0.02, 0.085); ticks(st.T_SN, st.G_TAKE, 0.05)                                 # Gilt keeps going ... until the freeze
    play('tap', st.T_SLAP, 0.42); place(sfx, pop_snd(12), st.T_SLAP, 0.12); play('thud', st.T_SLAP + 0.01, 0.22)    # pap: the quiet slap
    for k in range(3): place(sfx, clicks[(5 + k) % 12], st.T_SLAP + 0.34 + k * 0.14, 0.06)                          # tiptoe away
    place(sfx, tone(520, 330, 0.18) * np.hanning(int(0.18 * SR)), st.T_WI + 0.05, 0.04)                             # innocent little whistle-ish slide
    place(sfx, tone(150, 110, 0.2) * np.hanning(int(0.2 * SR)), st.G_LOOK, 0.04)                                    # Gilt's eyes drift over
    # the freeze sting: low hit, two stabbing notes, then silence (the drone is cut), only the heart keeps going
    play('boom', st.G_TAKE, 0.3); place(sfx, tone(311, 311, 0.14, 0.05, 0.5), st.G_TAKE, 0.11); place(sfx, tone(233, 233, 0.4, 0.2, 0.5), st.G_TAKE + 0.13, 0.1)
    place(sfx, pop_snd(13), st.G_TAKE + 0.02, 0.14)
    play('chime', st.T_INS, 0.3); play('tap', st.T_INS, 0.2)                                                         # the note, big
    # Act 3: Gilt reads it
    drone(st.T_GB - 0.05, st.T_GB + 0.2, 0.05); ticks(st.T_GB + 0.05, st.G_PAUSE, 0.07)
    for k, g in enumerate(st.G_READ): place(sfx, clicks[k], g, 0.05)
    ticks(st.G_PAUSE + 0.05, st.G_THUMB, 0.14)
    place(sfx, tone(380, 900, 0.55) * np.hanning(int(0.55 * SR)), st.G_THUMB, 0.05); play('tap', st.G_LOCK, 0.3); place(sfx, tone(1320, 1320, 0.3, 0.15), st.G_LOCK + 0.02, 0.05)
    heart(st.C_JOY, 0.4); heart(st.C_JOY + 0.32, 0.3)
    def bolt(name, g=1.0):
        tc, t1, t2 = st.run_times(name)
        if name != 'zip': place(sfx, tone(150, 110, 0.22) * np.hanning(int(0.22 * SR)), tc, 0.05 * g)      # crouch: low creak/wind-up
        play('whoosh', t1 - 0.04, 0.2 * g); place(sfx, pop_snd(int(t1 * 10)), t1, 0.15 * g)                   # launch + dust puff
        k = 0
        while t1 + 0.04 + k * 0.075 < t2 + 0.04:                                                               # fast footsteps
            play('thud', t1 + 0.04 + k * 0.075, 0.16 * g); place(sfx, clicks[k % 12], t1 + 0.045 + k * 0.075, 0.05 * g); k += 1
        play('thud', t2 + 0.15, 0.5 * g); place(sfx, clicks[7], t2 + 0.15, 0.3 * g)                          # door slams
    for k in ('urvi', 'pip', 'barley'): bolt(k)
    place(sfx, boing(0.45), st.Z_WAKE, 0.14)
    for tl in (st.Z_L1, st.Z_L2): play('whoosh', tl - 0.04, 0.05)
    k = 0
    while st.Z_SCR + k * 0.035 < st.Z_RUN:                                                                     # scramble: legs windmilling
        place(sfx, clicks[k % 12], st.Z_SCR + k * 0.035, 0.09); k += 1
    place(sfx, tone(700, 1400, 0.2) * np.hanning(int(0.2 * SR)), st.Z_SCR, 0.04)
    bolt('zip', 1.2); play('boom', st.run_times('zip')[2] + 0.13, 0.22)
    place(sfx, tone(900, 500, 0.25) * np.hanning(int(0.25 * SR)), st.C_SHADES, 0.06); place(sfx, boing(0.45), st.C_SHADES + 0.1, 0.09)
    place(sfx, tone(700, 300, 0.4) * np.hanning(int(0.4 * SR)), st.C_SHADES + 0.25, 0.04)
    # coffee
    place(sfx, tone(1500, 1500, 0.08, 0.04), st.K_POUR0 - 0.12, 0.06)
    g = noise(st.K_POUR1 - st.K_POUR0, 40) * (0.6 + 0.4 * np.abs(np.sin(np.arange(int((st.K_POUR1 - st.K_POUR0) * SR)) / SR * 2 * np.pi * 7)))
    place(sfx, g * np.hanning(len(g)) ** 0.3, st.K_POUR0, 0.1)
    for k in range(6): place(sfx, tone(400 + 90 * k, 520 + 90 * k, 0.05, 0.02), st.K_POUR0 + 0.1 + k * 0.14, 0.03)
    b = noise(0.4, 25); place(sfx, b * np.hanning(len(b)), st.K_SIP + 0.1, 0.04)
    play('chime', st.K_AHH, 0.25)
    k = 0
    for line in st.END_WORDS:
        for w_, hi in line: play('tap', st.END_T0 + k * st.WORD_DT, 0.5 if hi else 0.25); k += 1
    play('chime', st.END_T0 + (k - 1) * st.WORD_DT + 0.05, 0.4)
    # music
    def track(name, off, t0, t1, fin=0.6, fout=0.6, warp=None):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(off), '-t', str(t1 - t0 + 4), '-i', f'/workspace/stick/stick-engine/brand/music/{name}.m4a',
                              '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
        mu = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
        out = np.zeros((n, 2)); i0 = int(t0 * SR); m = min(int((t1 - t0 + 0.01) * SR), n - i0)
        tau = np.arange(m) / SR
        if warp: tau = warp(tau + t0) - warp(t0)
        idx = np.clip(tau * SR, 0, len(mu) - 1)
        for ch in range(2): out[i0:i0 + m, ch] = np.interp(idx, np.arange(len(mu)), mu[:, ch])
        env = np.clip((tvec - t0) / fin, 0, 1) * np.clip((t1 - tvec) / fout, 0, 1) if t0 > 0 else np.clip((t1 - tvec) / fout, 0, 1)
        return out * env[:, None]
    def spin_warp(t):                                      # music runs 2.4x while the clock spins (time flies)
        a, b = st.T_CLK, st.T_DUSK; return t + 1.4 * np.clip(t - a, 0, b - a)
    mel = track('wonder', 2.0, 0.0, st.T_PIP + 0.1, 0.6, 0.25, spin_warp)
    dis = track('discovery', 6.0, st.T_PIP, st.T_GB + 0.05, 0.3, 0.2)
    dis *= (1 - 0.97 * np.clip((tvec - st.G_TAKE) / 0.03, 0, 1) * np.clip(1 - (tvec - (st.T_INS - 0.02)) / 0.2, 0, 1))[:, None]     # the freeze: the music drops out, back at the note
    bld = track('build', 6.0, st.T_GB, st.T_COF + 0.05, 0.25, 0.2)
    bld *= (1 - 0.8 * np.clip((tvec - st.G_PAUSE) / 0.12, 0, 1) * np.clip(1 - (tvec - st.G_LOCK) / 0.15, 0, 1))[:, None]          # the pause: room goes quiet
    bld *= (1 - 0.85 * np.clip((tvec - (st.T_RZ + 0.05)) / 0.1, 0, 1) * np.clip(1 - (tvec - st.Z_SCR) / 0.1, 0, 1))[:, None]       # Zip's lonely beat (asleep, alone)
    glw = track('glow', 6.0, st.T_COF, st.DUR + 0.5, 0.5, 2.4)
    mm = (mel * 0.95 + dis * 0.85 + bld * 0.9 + glw * 0.95) * 0.3
    sf = np.stack([sfx, np.roll(sfx, int(SR * 0.006))], 1)
    mixd = mm + sf; mixd /= max(1e-9, np.abs(mixd).max()) / 0.8
    with wave.open(path, 'wb') as w_:
        w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(SR); w_.writeframes((mixd * 32767).astype(np.int16).tobytes())
