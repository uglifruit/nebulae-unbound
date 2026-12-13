# murmur: a voice that speaks a word per gate

A Csound instrument that talks. Every rise at **Reset** is a word she picks herself from her word bank (the
1,123 words in 40 topics, from sweet to dark), each one linked to the last by a rhyme or by its topic. Once she has
your beat she starts each word early, so its **vowel lands on the gate**. **Blend** moves her words onto the note at
Pitch while keeping a little of her own rise and fall, so a sequence of gates and notes becomes a spoken melody.
Left alone she talks at her own pace.

**Inspired by:** daylight noise's sweet nothings (its free source code read for how it works). Our own design,
code and words; the voice is a text-to-speech voice (Kokoro, bf_emma), and your own recordings can become another
bank.

**Bank:** Csound user (the page and button are in `nebulae_banks.txt` on the stick). Needs **firmware uf2_10** and
the stick's **words** folder (below).

## Panel map
```
            [ speed ]            speed   = HER PACE
 start                  size              (centre: gates only)
                                 start   = TEMPER (home)
 density    [ pitch ]  overlap   density = HOLD
                                 size    = DRIFT
       blend     window          overlap = SPACE
                                 blend   = TUNE
                                 window  = THROAT
                                 pitch   = THE NOTE 1V/oct

 [record]  [file]   [source]  [reset]  [freeze]
  CURSE     BANK     EARS      SAY      CHARM
  (new      (hold:   (on/off)  (or     (on/off)
  line)     first)             gate)
```

## Controls
| Control | Does |
|---|---|
| **Pitch** + 1 V/oct | **The note** her words move onto (C3 at the click), **as far as Blend says: with Blend fully left Pitch does nothing** (her own voice, untouched); it takes over as Blend comes up. It's folded by octaves into her range (within 7 semitones of her own note), so any octave of a sequence works |
| **Blend** | **Tune**: how much Pitch counts. Left: her own melody, as she said each word, and Pitch is ignored. Towards noon her words move onto the note; at noon they're on it with half her own rise and fall left in, and the sentence drifts down a little with the last word falling, as speech does. Right: on the note with only a trace of her contour, sung more than spoken |
| **Start** | **Temper**: her home topic, 40 steps from sweet (left: honey, kisses, flowers, velvet, lullabies ...) through the everyday (snow, rain, clocks, cities, machines ...) to dark (right: venom, hunger, knives, war, ruin, rot, bone, blood, graves, dread, void) |
| **Size** | **Drift**: how far she strays from home. Left: a chant, a circle of a few home words (fully left, even the same word again). Then words of the last one's topic, its rhymes and home. Right: anywhere, on a looser and looser tether |
| **Density** | **Hold**: she stretches each word's main vowel, walking its steady middle back and forth: left as spoken, right up to 1.6 s more (with gates, never longer than most of a beat) |
| **Window** | **Throat**: noon her own voice; left smaller and brighter, right larger and darker (the formants move, the pitch doesn't) |
| **Overlap** | **Space**: left dry, in the centre. Noon: sweet words come from all around you, dark ones from one place at a time (in front, off to one side, at your ear) for a few words, then another. Right: a room around her as well |
| **Speed** | **Her pace** when no gates come: the click = a natural pace, further either way faster (words tumbling out at the ends), towards the centre slower with long pauses, and **at the centre she waits for gates** |

| Button / jack | Does | LED |
|---|---|---|
| **Reset** (button or gate) | **Say**: a word a rise. After four rises she learns your beat (a steady pulse, or a repeating rhythm) and starts each word early so its vowel lands on the gate; if a gate she expected doesn't come, that word's beginning fades and it's said at the next gate. A pause much longer than the beat ends a sentence, and the number of words between pauses becomes her sentence length. When the gates stop for about two seconds (or four beats) she goes on at her own pace (unless Speed is at the centre) | flashes |
| **Freeze** (button or gate) | **Charm**: she says **her line**, 64 words, from the top, round and round, each at its own place in its sentence. Off: back to her own talk where she left it. On again: from the top again | on = her line |
| **Record** (button or gate) | **Curse**: a new line, picked at the temper and drift of that moment (they don't change it afterwards). If she's on her line, the new one starts from its top at her next word. Each load casts a line of its own | toggles |
| **File** | The **next word bank** (if there's more than one in the words folder). Held 1 s: the first | — |
| **Source** | **Ears**: the audio input's onsets say words too (a drum loop or a voice into the input makes her talk along); the input itself isn't heard | on = ears |
| **Pulse** out | **Talking**: high from each word's vowel to its end, low for 2 ms at each new vowel, so a rise a word (alt Overlap for other modes) | — |

## The words folder
murmur reads its words from the stick's **words** folder, which firmware uf2_10 copies to the module at the next
instrument load (once; then only when something changes). A bank is two files: `murmur_1_voice.wav` (every word
back to back) and `murmur_1_data.wav` (where each word's pitch periods and vowel are, its topic and rhyme). Banks 2,
3 and 4 (`murmur_2_...`) are optional: File steps through them. Without a bank she stays silent. `murmur_1_words.txt`
lists the words (for you; the module doesn't need it).

## How it behaves
- **Each word is linked to the last**: by a rhyme (night, light, white), by its topic, by home, or (with Drift
  right) from anywhere. She doesn't repeat a word among her last 64. Her sentences are four words long until your
  rests teach her otherwise (or set on alt Start); every other sentence ends on a rhyme for the one before
  (couplets).
- **Tune and gates together**: send a clock to Reset and a sequence to Pitch: each word sings its step, its vowel on
  the clock. Her consonants come before the beat, as a singer's do.
- **Sweet to dark**: Temper picks home; Drift lets her wander. Dark words also come from one place in the room
  (Space at noon), sweet ones from all around.
- **Hold** with Tune right turns words into sung notes with their consonants intact.

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Window** | **Scale** for the note: free (left), chromatic, major, minor, pentatonic, whole tone | free |
| alt **Overlap** | **Pulse mode**: talking (left) / talking for dark words only (the darker half of Temper) / a 10 ms pulse at each sentence's last word | talking |
| alt **Start** | **Sentence length**: learned from your rests (left), or fixed at 1 to 8 words | learned |
| alt **Blend** | **Output level** | 3 o'clock |

## Quick start
1. Put the **words** folder on the stick (beside the instruments) and install **firmware uf2_10** if you haven't.
2. Load `murmur`. With Speed at its click she starts talking at her own pace, sweet words near home.
3. Turn **Start** slowly right: her topics darken. Turn **Size** left for a chant, right for wandering.
4. Patch a clock into **Reset** and turn **Speed** to the centre: a word a beat; after four beats her vowels land
   on the clock.
5. Patch a sequence into **Pitch** and turn **Blend** to noon or right: the words sing the sequence (with Blend
   fully left, Pitch does nothing).
6. Turn up **Density** for held, half-sung vowels; move **Window** to change her throat.
7. Press **Freeze**: her line, from the top. Press **Record** for a new one.

## Some settings
| Scene | Speed | Start | Size | Blend | Density | Overlap |
|---|---|---|---|---|---|---|
| Sweet nothings at her own pace | click | 9 o'clock | 10 o'clock | 9 o'clock | left | noon |
| A chant on the beat (clock into Reset) | centre | 8 o'clock | far left | 1 o'clock | left | 10 o'clock |
| Spoken melody (clock + sequence) | centre | noon | noon | 2 o'clock | 9 o'clock | noon |
| Dark whispers around you | 11 o'clock | far right | 2 o'clock | 9 o'clock | left | noon |
| Hymn | 10 o'clock | 10 o'clock | 11 o'clock | right | 2 o'clock | right |
| Talking along with a drum loop (Source on) | centre | noon | 1 o'clock | 1 o'clock | left | 11 o'clock |

## Notes
- She speaks English words from a neural text-to-speech voice (Kokoro's bf_emma, Apache 2.0). The bank tool
  (`tools/murmur_bank.py`) can make banks from other voices, or from your own recordings: a folder of WAVs named
  after the words.
- Pitch moves through pitch-synchronous grains (each grain one of her own voice's periods), so her words keep their
  length and their consonants at any note.
- Every load starts a new stream of words and casts a new line.
