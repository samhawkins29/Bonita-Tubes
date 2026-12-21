// Robustness sweep of the GPM-hold loop (control.h only): different pumps,
// plumbing lag, wrong starting guesses and a noisy meter.
#include "../TunaTubeController/control.h"
#include <stdio.h>
#include <stdlib.h>
int main() {
  int runs = 0, bad = 0; double worstOver = 0, worstRipple = 0, worstErr = 0;
  const double fulls[] = {4.0, 6.0, 8.5, 12.0, 16.0};       // real flow at full power
  const double guesses[] = {4.0, 8.5, 15.5};                 // what the controller believes at first
  const double lags[] = {0.2, 0.6, 1.5, 3.0};                // water inertia, seconds
  const double noises[] = {0.0, 0.05};                       // meter noise, fraction
  const double targets[] = {3.0, 4.0, 5.5};
  srand(7);
  for (double full : fulls) for (double guess : guesses) for (double lag : lags) for (double noise : noises) for (double tgt : targets) {
    if (tgt > full * 0.95) continue;
    if (tgt < full * 0.2 * 1.05) continue;                    // below what the pump gives at its lowest power
    TubeSettings s{}; s.mode = MODE_GPM; s.targetGpm = (float)tgt; s.pulsesPerGal = 227; s.minDutyPct = 20; s.gpmAtFull = (float)guess;
    TubeLive l; double tgt2 = tgt, peakSave = 0, peak1 = 0; double flow = 0, peak = 0, lo = 1e9, hi = 0, sum = 0; int n = 0;
    const double dt = 0.5;
    for (int k = 0; k < 480; k++) {                           // 2 minutes at the target, then 2 minutes at a new one
      if (k == 240) { tgt2 = tgt * 0.75 < full * 0.21 ? tgt * 1.2 : tgt * 0.75; if (tgt2 > full * 0.95) tgt2 = tgt; s.targetGpm = (float)tgt2; peak = 0; lo = 1e9; hi = 0; sum = 0; n = 0; peak1 = peakSave; }
      if (k == 239) peakSave = peak;
      for (int sub = 0; sub < 50; sub++) { double want = l.duty < 0.12 ? 0 : full * l.duty; flow += (want - flow) * (0.01 / lag > 1 ? 1 : 0.01 / lag); }
      double meas = flow * (1 + noise * ((rand() % 2001) / 1000.0 - 1));
      tubeUpdateFlow(s, l, 0, (float)meas);
      tubeUpdateControl(s, l, (float)dt, 0.5f);
      if (flow > peak) peak = flow;
      if ((k >= 180 && k < 240) || k >= 420) { if (flow < lo) lo = flow; if (flow > hi) hi = flow; sum += flow; n++; }
    }
    double over1 = (peak1 - tgt) / tgt;                       // first ever start
    double over = tgt2 < tgt ? 0 : (peak - tgt2) / tgt2, ripple = (hi - lo) / tgt2, err = fabs(sum / n - tgt2) / tgt2;
    if (over1 > over) over = over1;
    runs++;
    if (over > worstOver) worstOver = over;
    if (ripple > worstRipple) worstRipple = ripple;
    if (err > worstErr) worstErr = err;
    bool fail = err > 0.03 || ripple > 0.06 + noise || over > (full > guess * 2 ? 0.50 : 0.30);   // looser only when the pump is over twice as strong as assumed
    if (fail || l.alarmNoFlow || l.alarmCantReach) { bad++; printf("FAIL full=%.1f guess=%.1f lag=%.1f noise=%.2f tgt=%.1f -> over=%.0f%% ripple=%.1f%% err=%.1f%%\n", full, guess, lag, noise, tgt, over * 100, ripple * 100, err * 100); }
  }
  printf("%d cases, %d failed. worst overshoot %.0f%%, worst steady ripple %.1f%%, worst steady error %.1f%%\n", runs, bad, worstOver * 100, worstRipple * 100, worstErr * 100);
  return bad ? 1 : 0;
}
