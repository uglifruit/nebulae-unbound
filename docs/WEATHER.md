# sc_weather: design notes

Built 2027-01-01. The owner asked for "something that creates wind/pink noise/atmospherics"; from five ideas
(Gale, Tint, Surf, Whistler, Far) the recommendation was to fold wind, sea and rain into one **Weather** instrument,
and the owner picked it ("Weather please"), then "Build it (I'm afk)" after the walk-through. Patch
`sc/31_sc_weather.scd`, tests `tools/sc_weather_tests.py`, guide `docs/manual/19v_sc_weather.md`, start card
`docs/manual/start/sc_weather.md`.

## Walk-through (2027-01-01: two rounds, all recommended)
| # | Question | The owner's answer |
|---|---|---|
| 1 | Engine | **SuperCollider** |
| 2 | How the scenes combine | **Scenes on File (5 s crossfade) + the alt layer as a mixer** (alt Start / Size / Density / Overlap = wind / rain / sea / thunder, starting from the scene's mix) |
| 3 | Speed | **Intensity** (calm .. gale; its jack = gusts) |
| 4 | Pitch | **Tunes the howl** (1V/oct) |
| 5 | Record / Freeze | **Change / Hold**: the weather moves on its own; hold stops it changing where it is |
| 6 | Source tap | **Indoors**: through a window |
| 7 | Reset | **The scene's event**: blast, cloudburst, big wave, thunder |
| 8 | Blend | **Your sound out in the weather** |

## Decisions made while building (for review)
| # | Decided | Why / alternatives |
|---|---|---|
| 1 | **Seven synths: wx_sky (intensity + gusts to a 4-channel control bus) → wx_wind / wx_rain / wx_sea / wx_thunder → wx_in → wx_out**; a layer at level 0 is paused 1 s after it falls silent | WIND alone costs 4 % of the PC, STORM 9 % |
| 2 | **sclang is the weather director**: the scene crossfade, the alt overrides, Record's wander, the waves' and thunder's timing (random, seeded in the tests) | The tests render exactly what the module plays; no demand-rate tricks for jittered periods |
| 3 | **Speed in raw steps (`speedsteps,hold`, uf2_17): 160 raw steps (40 detents) calm .. full; 2+ steps a pass count up to 2.5 times; both ends stop**; after 2 s without steps, intensity = Speed's position (older firmware) | The position held keeps intensity where you left it; uf2_20's jack arrives alone as gusts (±0.5 intensity at ±5 V) |
| 4 | **Pitch in semitones from C3 at the click, folded into 65 .. 520 Hz; the openings sound root, fifth, octave, twelfth, the whistles the 6th, 8th and 12th harmonics**, bending up to half a semitone with the wind | A fifth stack sits in major or minor; "musical weather you can keep in key" |
| 5 | **Density = detail**: wind turbulence (0.5 .. 4 Hz), rain = big sparse drops .. fine dense rain (30 .. 1430 drops/s a side at full, the level held), sea = a wave every 14 s .. 3.5 s | One word across the layers |
| 6 | **Overlap = gustiness**: the gust depth (held by Freeze), rain squalls, the waves' size and timing spread | — |
| 7 | **Window = surface**: the rain on leaves / roof / tent / water (one drop model whose settings glide between the four), the beach sand .. shingle, the leaves also rustle in the wind | Four separate drop models cost 4.6 % of the PC; the gliding one ~2 % |
| 8 | **Start = near / far**: air absorption (18 kHz .. 2.2 kHz), −5 dB, more of the space; thunder further too | — |
| 9 | **Size = the space**: a reverb from open ground (4 % wet) to big, and past 0.55 a valley's echoes (0.47 / 0.71 s, cross-fed) | Thunder rolling round a valley |
| 10 | **The wind**: a band of pink noise rising with the wind speed, brown-noise buffeting, four openings (Resonz, bandwidth 1.2 %) each sounding past its own wind speed, three whistles (0.4 %) past 0.6 .. 0.9, leaves rustling; the right side hears each gust 0.35 s after the left | A gust crossing the stereo field |
| 11 | **The sea**: each wave (two voices taking turns) = a swelling low rumble, the crash (noise opening to 9.5 kHz, size^1.6), the backwash (sand = a falling hiss, shingle = pebble clicks), panned and drawing back to the centre; a bed of surf under it; size 0.1 .. 1.0 with intensity | — |
| 12 | **Thunder**: two voices, a crack (close only: distance², noise 300 Hz .. 6 kHz), under it a low boom (close only: brown noise through a resonant low-pass falling 140 → 45 Hz over 1.75 s, landing with the crack; added 2027-01-01 after the owner's hardware report that the close clap sounded "more like a whip"), and a rolling rumble (brown noise with bumps, darker and longer with distance); in STORM about one every 18 s at intensity 0.5 (Poisson, at least 4 s apart); Reset = close (distance 0 .. 0.12) | — |
| 13 | **Record's wander**: intensity ±0.18 (Ornstein-Uhlenbeck, 40 s), each layer's share ±0.2 (70 s), a front every 2 to 6 minutes (+0.2 .. 0.35 over 50 .. 100 s); off = back to your settings in ~8 s; Freeze stops it where it is | "Fronts pass" |
| 14 | **Indoors**: the outside through two 750 Hz low-passes (the glass), rain tapping on it (soft taps at 1.2 .. 3 kHz with a 1.3 ms rise, most of them quiet and the loudest capped, and a wash of water running down the glass; the first version's sharp 3 .. 8 kHz ticks, up to 90 a second a side and not behind the glass, were heard as "lots of clicking" on hardware, 2027-01-01), a whistle in the frame (the howl's root × 8) past wind 0.55, a rattle past 0.8, your sound in the room unfiltered, the reverb gliding to a small room | One reverb for both (a second cost 1.2 %) |
| 15 | **Your sound**: a wavering delay (a little Doppler) and a flutter of level and tone that grow with the wind, then the same distance and space as the weather | — |
| 16 | **Levels** balanced A-weighted: each layer alone about −31 dB A at intensity 0.5; a safety soft clip above 0.7 | The sea and thunder read loud on plain rms (their rumble) |
| 17 | **A new sky each load** (the synths' seed random live, fixed in the tests) | — |
| 18 | **Stick name `31_sc_weather.scd`**; nickname ATMOSPHERICS | — |

## Tests (`python tools/sc_weather_tests.py`, 2027-01-01: all pass)
| Part | Result |
|---|---|
| logic | Speed's steps (a detent = 0.025, 40 detents, spun = 2x, the ends), the fallback to Speed's position after 2 s, File (the first second ignored, the 5 s smoothstep, round the four), alt levels (pickup, the alt reset, the next scene clears them), howl / width / tune, the root (semitones, folding), Reset per scene (and nothing when that layer is down), Record's wander (10 minutes: sd 0.19, within ±0.4, a front, drift) and settling, Freeze stopping it, the waves' period (30 / 114 in 400 s at 14 / 3.5 s), Freeze keeping their size, thunder (31 in 10 minutes, ≥ 4 s apart), pausing and running the layers |
| nrt | the wind +21 dB and brighter from 0.15 to 0.85, decorrelated; the howl 15 dB over the gaps, on G with the jack +7; rain crest 11.7 (big drops) vs 4.5 (fine) at about the same level; surfaces tent 368 Hz < roof 1.5 kHz < water 2.8 kHz < leaves 6.9 kHz; a crash every ~7 s, the big wave +9 dB; close thunder cracks, far doesn't; a close strike's first 0.1 s +34 dB at 60-250 Hz over 2-8 kHz (the boom) and still cracking; close strikes over a storm at 0.9 peak 0.97; indoors −20 dB above 2 kHz and no clicks (the peaks above 3 kHz ≥ 14 dB under the whole; the old ticks reached −11 dB); far −24 dB at 4-16 kHz; the input +29 dB at 440 Hz, wavering, unfiltered indoors; File crossfades without a step or click; Freeze halves the gusts' level swing; blast +10 dB, cloudburst +9 dB, the Speed jack +14 dB; levels per scene rising with intensity, peaks ≤ 0.95; stress 40 s finite, peak 0.87 |
| module | storm and stress through **the module's own scsynth under qemu**: the same as the PC's render (largest sample difference 1e-6 / 2e-5) |
| live | boots (server muted, maxLogins 4), every control over the firmware's OSC encoder, the log in order, **CPU 9.3 % of the PC in STORM** (9.0 % before the boom; 13.8 % before the drop model and the shared noises) |

## Not done / to hear on hardware
- The companion display shows the alt layer levels (alt Start / Size / Density / Overlap) as WIND's after a load (the config chunk's `start_alt,1`, tools/sc_altdefaults.py, 2027-01-02): they follow the scene inside the patch, and the display reads only the firmware, so after File they show the last values the firmware held.
- CPU on the Pi 4 in STORM (9 % of the PC, about harmonium's 8.3 %).
- Whether 40 detents end to end suits Speed, and how the gusts feel from an LFO on the jack.
- The sound itself: whether the wind, surf and rain convince, whether the howl sits well, the indoor glass.
- Ideas for later: rain dripping on after the rain stops, birds in the lulls (the aviary idea), night insects.
