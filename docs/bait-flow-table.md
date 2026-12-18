# Bonita Bullets: bait flow table

How the app picks a flow for each bait species and weight. The numbers below are produced by
the model in `app/src/main/assets/index.html` (between `BAIT_BEGIN` and `BAIT_END`), so this
table and the app cannot drift apart: change the model, then regenerate this file.

**Status: calculated from published fish physiology, not yet tested on live bait.** Treat the
flows as starting points and tune them with the app's fish trials.

## The table (GPM per tube)

| Species | under 1 lb | 1 lb | 1.5 lb | 2 lb | 3 lb | 4 lb | 5 lb | 6 lb or more |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Little tunny (bonita, false albacore) | 3 | 3 | 3 | 4 | 6.25 | 7.75 | 8.25 * | 8.25 ⚠ |
| Skipjack tuna | 3 | 3 | 3.5 | 4 | 7.25 | 7.75 | 8.25 * | 8.25 ⚠ |
| Blackfin tuna | 3 | 3 | 3 | 4 | 5.75 | 7.75 | 8.25 * | 8.25 ⚠ |
| Atlantic bonito | 3 | 3 | 3 | 4 | 6.25 | 7.75 | 8.25 * | 8.25 ⚠ |
| Bullet tuna (frigate mackerel) | 3 | 3.25 | 3.5 | 4 | 7.75 | 8.25 * | 8.25 * | 8.25 ⚠ |
| Mackerel (Spanish or tinker) | 3 | 3 | 3 | 3 | 5.25 | 5.75 | 6 | 6.5 |
| Blue runner (hardtail) | 3 | 3 | 3 | 3 | 3 | 3 | 3.5 | 4 |
| Goggle eye | 3 | 3 | 3 | 3 | 3 | 3 | 3.5 | 4 |
| Speedo (redtail scad) | 3 | 3 | 3 | 3 | 3 | 3 | 3.5 | 4 |
| Mullet | 3 | 3 | 3 | 3 | 3 | 3 | 3.5 | 4 |

`*` the pump's full flow, with no safety margin left. `⚠` the pump cannot meet the bare need.

## What the pump cannot meet

One Attwood T800 per tube gives about 8.3 GPM at full speed.

- **Little tunny (bonita, false albacore)**: no margin left at 5 lb; pump cannot meet the bare need at 6 lb or more (wants 9.2 GPM)
- **Skipjack tuna**: no margin left at 5 lb; pump cannot meet the bare need at 6 lb or more (wants 9.2 GPM)
- **Blackfin tuna**: no margin left at 5 lb; pump cannot meet the bare need at 6 lb or more (wants 9.2 GPM)
- **Atlantic bonito**: no margin left at 5 lb; pump cannot meet the bare need at 6 lb or more (wants 9.2 GPM)
- **Bullet tuna (frigate mackerel)**: no margin left at 4 lb, 5 lb; pump cannot meet the bare need at 6 lb or more (wants 9.2 GPM)

Blue runner, goggle eye, speedo, mullet and mackerel are within the pump at every listed size.
A 4 in tube bore also limits bait to roughly 3 lb, so the 4 lb and heavier columns matter
mostly for the 5 in tubes.

## The method

The flow is the larger of two needs, times a margin, limited to the pump.

### 1. Ram need (tunas, bonito, mackerels)

These fish cannot pump water over their gills. They breathe by swimming with the mouth open,
so in a tube the water has to move past the mouth at least as fast as the fish would swim.

1. **Length from weight.** Fork length scales with the cube root of weight, anchored on a
   measured fish of that species: `L = L0 x (W / W0)^(1/3)`.
2. **Minimum speed.** `speed = body lengths per second x L`. The body lengths per second are
   the minimum speeds Magnuson computed for each species to keep from sinking, which he found
   match the speeds the fish actually hold.
3. **Jet to GPM.** The head nozzle aims a jet at the mouth. `GPM = speed x nozzle area`. The
   nozzle is 19 mm for baits up to 1 kg and 25 mm above that. 8.3 GPM through 19 mm is 1.85 m/s.

| Species in the app | Data taken from | Anchor fish (L0, W0) | Body lengths per second |
|---|---|---|---|
| Little tunny | kawakawa, *Euthynnus affinis* (same genus) | 36 cm, 832 g | 1.5 |
| Skipjack tuna | skipjack, *Katsuwonus pelamis* | 39 cm, 1,090 g | 1.8 at 39 cm, falling to 1.6 at 48 cm |
| Blackfin tuna | small yellowfin, *Thunnus albacares* (same genus) | 35 cm, 858 g | 1.3 |
| Atlantic bonito | Pacific bonito, *Sarda chiliensis* (same genus) | 57 cm, 2,320 g | 1.3 |
| Bullet tuna | bullet mackerel, *Auxis rochei* | 31 cm, 498 g | 1.8 |
| Mackerel | chub mackerel, *Scomber japonicus* | 34 cm, 390 g | 1.0 (assumed, see below) |

Blue runner, goggle eye, speedo and mullet pump their own gills, so they have no ram need.

### 2. Oxygen need (every species)

`GPM = weight x oxygen use / (oxygen in the water - lowest safe oxygen)`

- **Oxygen use, tunas:** 1,300 mg per kg per hour, the median measured on just-caught
  skipjack in their first 2.2 hours of captivity (range 900 to 2,500). Settled fish in the
  lab used 520. All five tuna and bonito entries use the skipjack figure.
- **Oxygen use, other fish:** `1,300 x (kg / 0.012)^-0.2` mg per kg per hour. This starts from
  the maximum rates measured on 8 to 17 g reef fishes at 28.5 C (about 1,150 to 1,800) and
  scales down with body size by the usual fish exponent of -0.2. It gives about 630 for a
  1 lb fish. Mackerel use 1.5 times this.
- **Oxygen in the water:** 6.2 mg/L, sea water saturated with air at 30 C. This assumes the
  well is being fed fresh sea water. Recirculated well water holds less.
- **Lowest safe oxygen:** 4.5 mg/L. Skipjack showed distress below about 4 mg/L, and half
  died within 4 hours at that level.

### 3. Margin and limits

- The larger need is multiplied by 1.25, because the jet spreads and the fish does not sit
  perfectly on the nozzle, then rounded up to the next 0.25 GPM.
- Nothing is set below 3 GPM, the controller's "low for fish" alarm level.
- Nothing is set above 8.25 GPM.

## Worked examples

| Species | Weight | Fork length | Speed at mouth | Nozzle | Ram need | Oxygen need | Bare need | Set to |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Little tunny | 1 lb | 29 cm | 0.44 m/s (1.50 L/s) | 19 mm | 2.0 | 1.5 | 2.0 | 3 |
| Little tunny | 2 lb | 37 cm | 0.56 m/s (1.50 L/s) | 19 mm | 2.5 | 3.1 | 3.1 | 4 |
| Little tunny | 3 lb | 42 cm | 0.64 m/s (1.50 L/s) | 25 mm | 5.0 | 4.6 | 5.0 | 6.25 |
| Little tunny | 5 lb | 50 cm | 0.75 m/s (1.50 L/s) | 25 mm | 5.9 | 7.6 | 7.6 | 8.25 * |
| Little tunny | 6 lb | 53 cm | 0.80 m/s (1.50 L/s) | 25 mm | 6.2 | 9.2 | 9.2 | 8.25 ⚠ |
| Skipjack | 1 lb | 29 cm | 0.52 m/s (1.80 L/s) | 19 mm | 2.4 | 1.5 | 2.4 | 3 |
| Skipjack | 2 lb | 37 cm | 0.66 m/s (1.80 L/s) | 19 mm | 3.0 | 3.1 | 3.1 | 4 |
| Skipjack | 3 lb | 42 cm | 0.73 m/s (1.73 L/s) | 25 mm | 5.7 | 4.6 | 5.7 | 7.25 |
| Skipjack | 5 lb | 50 cm | 0.80 m/s (1.60 L/s) | 25 mm | 6.2 | 7.6 | 7.6 | 8.25 * |
| Skipjack | 6 lb | 53 cm | 0.85 m/s (1.60 L/s) | 25 mm | 6.6 | 9.2 | 9.2 | 8.25 ⚠ |
| Mackerel | 1 lb | 36 cm | 0.36 m/s (1.00 L/s) | 19 mm | 1.6 | 1.1 | 1.6 | 3 |
| Mackerel | 2 lb | 45 cm | 0.45 m/s (1.00 L/s) | 19 mm | 2.0 | 1.9 | 2.0 | 3 |
| Mackerel | 3 lb | 52 cm | 0.52 m/s (1.00 L/s) | 25 mm | 4.0 | 2.7 | 4.0 | 5.25 |
| Mackerel | 5 lb | 61 cm | 0.61 m/s (1.00 L/s) | 25 mm | 4.8 | 4.0 | 4.8 | 6 |
| Mackerel | 6 lb | 65 cm | 0.65 m/s (1.00 L/s) | 25 mm | 5.1 | 4.6 | 5.1 | 6.5 |
| Blue runner | 1 lb | n/a | n/a | 19 mm | 0.0 | 0.7 | 0.7 | 3 |
| Blue runner | 2 lb | n/a | n/a | 19 mm | 0.0 | 1.3 | 1.3 | 3 |
| Blue runner | 3 lb | n/a | n/a | 25 mm | 0.0 | 1.8 | 1.8 | 3 |
| Blue runner | 5 lb | n/a | n/a | 25 mm | 0.0 | 2.7 | 2.7 | 3.5 |
| Blue runner | 6 lb | n/a | n/a | 25 mm | 0.0 | 3.1 | 3.1 | 4 |

Needs are in GPM. The step up at 3 lb is the change from the 19 mm to the 25 mm nozzle: a
wider jet needs more water for the same speed.

## What is measured and what is assumed

| Input | Standing |
|---|---|
| Minimum speeds for skipjack, kawakawa, bonito, yellowfin, bullet mackerel | Published (Magnuson 1973, Table 3) |
| Anchor lengths and weights | Published (same table; mackerel from Roberts and Graham 1979) |
| Just-caught skipjack oxygen use and low-oxygen limit | Published (Gooding and others 1981) |
| Little tunny, blackfin and Atlantic bonito | Stand-ins from the closest measured relative. Not measured on these species |
| Mackerel minimum speed of 1.0 body length per second | Assumed. The source says adults depend on ram ventilation and swim steadily below 2 body lengths per second, but gives no minimum |
| Mackerel oxygen use at 1.5 times other fish | Assumed. The source says only that it is high |
| Oxygen use of blue runner, goggle eye, speedo, mullet | Scaled from small reef fish, not measured on these species |
| Oxygen at saturation, 6.2 mg/L at 30 C | Standard solubility value, not checked against a source in this work |
| Cube-root length scaling | Assumed (fish keep their shape as they grow) |
| The whole jet reaching the mouth at nozzle speed, and the 1.25 margin | Engineering assumptions, to be checked with a flow test |
| Magnuson's speeds are for staying level, not for breathing | The breathing minimum is not published for these species. The staying-level speed is used as a safe upper stand-in |

Charter practice runs higher on big baits than this model reaches: Marlin magazine quotes at
least 1,000 GPH (16.7 GPM) per tube for 10 lb skipjack and bonito, which is twice what this
pump gives. For baits up to about 4 lb the model lands at or above that rule scaled by weight.
The same magazine records skippers timing tube fill at 22 seconds for a 5 lb skipjack and
15 seconds for a 12 lb tuna, and running faster in hot water.

## Sources

- Magnuson, J. J. 1973. Comparative study of adaptations for continuous swimming and hydrostatic equilibrium of scombroid and xiphoid fishes. Fishery Bulletin 71(2). https://swfsc-publications.fisheries.noaa.gov/publications/CR/1973/7323.PDF
- Gooding, R. M., W. H. Neill and A. E. Dizon. 1981. Respiration rates and low-oxygen tolerance limits in skipjack tuna. Fishery Bulletin 79(1). https://swfsc-publications.fisheries.noaa.gov/publications/CR/1981/8117.PDF
- Roberts, J. L. and J. B. Graham. 1979. Effect of swimming speed on the excess temperatures and activities of heart and red and white muscles in the mackerel, *Scomber japonicus*. Fishery Bulletin 76(4). https://swfsc-publications.fisheries.noaa.gov/publications/CR/1979/7930.PDF
- Brill, R. W. 1987. On the standard metabolic rates of tropical tunas. Fishery Bulletin 85(1). https://swfsc-publications.fisheries.noaa.gov/publications/CR/1987/8715.PDF (background: tuna resting rates are over five times those of other active fish)
- Rummer, J. L., S. A. Binning, D. G. Roche and J. L. Johansen. 2016. Methods matter: considering locomotory mode and respirometry technique when estimating metabolic rates of fishes. Conservation Physiology 4(1). https://pmc.ncbi.nlm.nih.gov/articles/PMC4922262
- Marlin magazine, Livewell 101. https://www.marlinmag.com/livewell-101/
- Marlin magazine, The Evolution of Tuna Tubes. https://www.marlinmag.com/howto/tuna-tubes-evolution-history/
- Salt Water Sportsman, How to Use Tuna Tubes. https://www.saltwatersportsman.com/?p=53460
