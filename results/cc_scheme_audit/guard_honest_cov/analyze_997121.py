"""Print a comparison of 997121 vs 998520 under base and a2, from diagnose_997121.py output."""
import sys, json, numpy as np

def nearest(rows, t):
    ts = np.array([r['t'] for r in rows])
    return rows[int(np.argmin(np.abs(ts - t)))]

def window(rows, t0, t1):
    return [r for r in rows if t0 - 1e-9 <= r['t'] <= t1 + 1e-9]

def burst(rows, t0, t1):
    w = window(rows, t0, t1)
    along = [r['gnss_along'] for r in w]
    horiz = [r['gnss_horiz'] for r in w]
    if not along:
        return {}
    signs = np.sign(along)
    # longest same-sign run
    best = cur = 1
    for i in range(1, len(signs)):
        if signs[i] != 0 and signs[i] == signs[i-1]:
            cur += 1; best = max(best, cur)
        else:
            cur = 1
    return dict(n=len(along), along=along, max_abs=float(np.max(np.abs(along))),
                max_horiz=float(np.max(horiz)), mean_along=float(np.mean(along)),
                same_sign_run=int(best), all_along=along, all_horiz=horiz, ts=[r['t'] for r in w])

def infer_reseeds(rows, c=1.0):
    """Reseed at t_{j-1} if 30s cadence and B at j is close to A at j-1."""
    out = []
    last = -1e9
    for j in range(1, len(rows)):
        r0, r1 = rows[j-1], rows[j]
        if 'A_dv_along' not in r0:
            continue
        # After a reseed, B's error at the next GNSS should start near A's just-updated error
        # and often |B_dv - A_dv_prev| is small while B_sig_v jumps toward sqrt(c)*A_sig
        dt = r1['t'] - r0['t']
        if r0['t'] - last < 29.0:
            continue
        close = abs(r1['B_dv_along'] - r0.get('A_dv_along', 99)) < 0.08 or abs(r1['B_dv_along'] - r0['B_dv_along']) > 0.15
        # cadence: default period 30 s, first after start+something
        if (len(out) == 0 and r0['t'] >= 29) or (out and 29.0 <= r0['t'] - last <= 35):
            # confirm with g small (reseed requires g < 25)
            if r0.get('g', 0) is not None and r0.get('g', 0) < 25:
                out.append(r0['t']); last = r0['t']
    return out

def describe(rec):
    rows = rec['rows']
    alarm = rec['alarm']
    reseeds = rec.get('reseeds') or infer_reseeds(rows)
    # keep only unique sorted
    reseeds = sorted(set(float(t) for t in reseeds if t is not None))
    print(f"\n==== seed {rec['seed']}  variant {rec['variant']}  alarm {alarm}  reseeds {reseeds}")
    if alarm is None:
        t_focus = 460.0
    else:
        t_focus = alarm
    # last reseed before alarm/focus
    last = max((t for t in reseeds if t <= t_focus), default=None)
    print(' last reseed before focus:', last)
    if last is not None:
        rA = nearest(rows, last)
        print('  at reseed t=%.1f: u=%.2f a_long=%.2f' % (rA['t'], rA['u'], rA['a_long']))
        print('  A: dv_along=%.3f n_vel=%.2f n_att=%.2f n9=%.2f dpit=%.3f deg NIS=%.2f sig_v=%.3f'
              % (rA.get('A_dv_along', np.nan), rA.get('A_n_vel', np.nan), rA.get('A_n_att', np.nan),
                 rA.get('A_n9', np.nan), rA.get('A_dpit', np.nan), rA.get('A_nis', np.nan), rA.get('A_sig_v', np.nan)))
        print('  B: dv_along=%.3f n_vel=%.2f n_att=%.2f n9=%.2f dpit=%.3f deg q/3=%.2f g=%.1f sig_v=%.3f'
              % (rA['B_dv_along'], rA['B_n_vel'], rA['B_n_att'], rA['B_n9'], rA['B_dpit'], rA['q3'], rA['g'] or 0, rA['B_sig_v']))
        b = burst(rows, last - 8.0, last)
        print('  GNSS along-track error in [%.0f, %.0f] s: n=%s max|along|=%s max horiz=%s values=%s'
              % (last-8, last, b.get('n'), None if not b else round(b['max_abs'], 2),
                 None if not b else round(b['max_horiz'], 2),
                 None if not b else [round(x, 2) for x in b['along']]))
        # growth after reseed until peak |B_dv| or alarm
        w = window(rows, last, t_focus)
        if w:
            peak = max(w, key=lambda r: abs(r['B_dv_along']))
            print('  after reseed, peak |B dv_along|=%.3f at t=%.1f (n_vel=%.1f n9=%.1f q/3=%.2f g=%.1f dpit=%.3f u=%.2f a_long=%.2f)'
                  % (peak['B_dv_along'], peak['t'], peak['B_n_vel'], peak['B_n9'], peak['q3'], peak['g'] or 0,
                     peak['B_dpit'], peak['u'], peak['a_long']))
            # speed change
            us = [(r['t'], r['u'], r['a_long']) for r in w if abs(r['a_long']) >= 0.4]
            if us:
                print('  |a_long|>=0.4 after reseed:', [(round(t,1), round(u,2), round(a,2)) for t,u,a in us[:12]], '...' if len(us)>12 else '')
            if alarm:
                ra = nearest(rows, alarm)
                print('  at alarm t=%.1f: B dv=%.3f n_vel=%.1f q/3=%.2f g=%.1f u=%.2f'
                      % (ra['t'], ra['B_dv_along'], ra['B_n_vel'], ra['q3'], ra['g'] or 0, ra['u']))
    # also print a compact timeline 360-480 or 300-480
    t0, t1 = (360, 480) if rec['seed'] == 998520 else (390, 480)
    print('  timeline t, u, a, gnss_along, A_dv, A_nvel, B_dv, B_nvel, B_n9, q/3, g, dpit')
    for r in window(rows, t0, t1):
        if int(round(r['t'])) % 2 != 0 and (alarm is None or abs(r['t']-alarm)>0.1) and (last is None or abs(r['t']-last)>0.1):
            continue
        print('   %6.1f u=%5.2f a=%5.2f eG=%5.2f  A dv=%6.3f nV=%5.2f  B dv=%6.3f nV=%5.1f n9=%5.1f q3=%5.2f g=%6.1f dpit=%6.3f'
              % (r['t'], r['u'], r['a_long'], r['gnss_along'],
                 r.get('A_dv_along', np.nan), r.get('A_n_vel', np.nan),
                 r['B_dv_along'], r['B_n_vel'], r['B_n9'], r['q3'], r['g'] or 0, r['B_dpit']))

if __name__ == '__main__':
    data = json.load(open(sys.argv[1]))
    for rec in data:
        describe(rec)
