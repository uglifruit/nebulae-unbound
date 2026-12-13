"""murmur's vocabulary: 40 topics, sweet (0) to dark (39), about 30 words each (our own list; no profanity).

tools/murmur_bank.py reads TOPICS in this order. A word is kept in the first topic that lists it, and a word missing
from the CMU Pronouncing Dictionary (its rhyme sound comes from there) is dropped, with a note.
"""

TOPICS = [
    ("honey", "honey sugar syrup candy caramel toffee nectar sweet cream custard cookie cupcake fudge butter vanilla "
              "cinnamon marzipan lollipop sundae sherbet biscuit pudding jam peach cherry berry plum melon apricot "
              "dessert"),
    ("kiss", "kiss lips darling sweetheart lover beloved embrace cuddle tender adore cherish honeymoon valentine "
             "promise forever smile blush heart dear precious angel together devotion romance passion caress "
             "longing yearning sigh wink"),
    ("bloom", "bloom blossom rose petal tulip lily daisy violet orchid jasmine lavender poppy bouquet garden flower "
              "bud stem pollen daybreak magnolia peony iris clover marigold sunflower lilac primrose honeysuckle "
              "fragrance perfume"),
    ("velvet", "velvet silk satin lace feather pillow blanket cushion cashmere linen ribbon cotton fleece fur "
               "downy soft smooth gentle warm cosy quilt hammock slipper shawl mitten wool plush tassel silken"),
    ("lullaby", "lullaby cradle dream sleep slumber hush cocoa rock nursery baby bedtime yawn drowsy doze nap "
                "snuggle teddy story fairy wish twinkle quiet rest bedside moonbeam dreamer lantern "
                "sleepy hum"),
    ("sunlight", "sunlight sunshine morning dawn daylight golden bright glow shine summer sunny beam radiant warmth "
                 "noon sunrise sunbeam glimmer gleam shimmer dazzle halo sparkle glitter rainbow amber blaze "
                 "lemon yellow"),
    ("ocean", "ocean sea wave tide shore beach sand shell coral pearl dolphin whale harbour sail island lagoon "
              "surf spray foam ripple current reef anchor lighthouse seagull salt breeze voyage mermaid "
              "driftwood"),
    ("meadow", "meadow field hill valley river stream brook pond willow oak birch fern moss grass clover hay "
               "orchard lamb pony robin sparrow butterfly bee cricket acorn nest blackbird wren thrush "
               "dandelion"),
    ("feast", "feast bread cake pie soup tea coffee wine cheese apple orange lemonade banquet supper breakfast "
              "dinner picnic toast roast honeycomb pancake muffin waffle sandwich salad olive grape plate "
              "spoon bowl"),
    ("dance", "dance waltz tango twirl spin step sway swing skip leap glide rhythm music ballroom partner "
              "polka jig ballet tiptoe pirouette shuffle stomp clap twist bounce hop foxtrot samba tambourine "
              "conga"),
    ("song", "song sing melody chorus verse harmony tune note voice choir echo whistle humming violin piano "
             "flute harp guitar drum trumpet cello lute bell chime anthem ballad carol lyric serenade aria"),
    ("starlight", "starlight star moon comet planet galaxy orbit heaven sky cosmos meteor nebula eclipse twilight "
                  "constellation venus mars saturn jupiter universe infinite telescope astronaut rocket satellite "
                  "stardust gloaming midnight aurora zenith"),
    ("travel", "travel journey road train ticket station suitcase map compass passport airport flight wander "
               "roam path bridge highway tunnel border horizon distance postcard caravan bicycle carriage "
               "ferry voyager traveller arrival departure"),
    ("home", "home house door window kitchen chimney hearth fireside garden gate porch attic cellar stairs "
             "table chair mirror candle kettle teapot clock carpet curtain cupboard drawer basket key "
             "doorstep roof wall"),
    ("snow", "snow frost ice winter snowflake blizzard sleet glacier icicle frozen chill cold crisp white "
             "polar arctic sledge skate snowman mitten igloo pine fir december january freeze shiver "
             "powder thaw drift"),
    ("rain", "rain drizzle shower puddle cloud umbrella raincoat drip drop splash mist fog damp wet dew grey "
             "monsoon downpour gutter window rooftop trickle soak pour patter overcast misty murky soggy "
             "flood"),
    ("wind", "wind gale gust breeze whirl whistle howl hurricane tornado cyclone flutter kite sail weather "
             "vane draught blustery sweep swirl rattle shutter chime gusty windy airy wild blow blown "
             "flurry tempest"),
    ("clock", "clock tick tock hour minute second time watch calendar dial hand alarm pendulum chime early "
              "late today tomorrow yesterday century decade moment forever never always again soon wait "
              "timer countdown"),
    ("city", "city street avenue lane square tower bridge market traffic taxi bus subway neon siren crowd "
             "cafe office alley corner pavement signpost billboard skyline downtown waterfront lamppost "
             "rooftops district factory warehouse"),
    ("machine", "machine engine motor gear wheel lever piston cog wire cable battery circuit robot signal "
                "static radio screen pixel digital electric switch button dial antenna engineer metal steel "
                "rust bolt spring"),
    ("glass", "glass crystal prism lens diamond window bottle vase jewel sapphire emerald ruby opal quartz "
              "mirror sharp shatter shard splinter clear transparent fragile brittle crack chandelier "
              "goblet marble bead sequin"),
    ("shadow", "shadow shade dusk dim dark gloom silhouette secret hidden veil mask hood cloak stranger "
               "whisper rumour lurk creep sneak spy behind under alone stillness silence hollow corridor "
               "doorway keyhole echoing"),
    ("smoke", "smoke ash soot cinder ember haze fume vapor steam smog charcoal chimney cigarette incense "
              "smolder choke cough grey bitter sulphur tar coal furnace kiln dust grime smudge stain fumes "
              "smoky"),
    ("fever", "fever sick sweat ache pain wound bruise scar bandage nurse doctor hospital pill potion cure "
              "plague infection itch rash burn chill cough sneeze faint dizzy pale delirium remedy medicine "
              "illness"),
    ("storm", "storm thunder lightning flash bolt rumble roar crash torrent deluge squall hail tumult turmoil "
              "upheaval chaos fury rage wrath violent wild darkened ominous menace warning siege grisly "
              "cloudburst stormy"),
    ("fire", "fire flame blaze burn scorch inferno spark torch wildfire bonfire candle match ignite kindle "
             "molten lava volcano sear singe char heat furnace crackle flicker fiery burning ablaze "
             "combust flare rocket"),
    ("thorn", "thorn spike needle pin nettle bramble barb briar thistle claw splinter prick sting sting thorny "
              "jagged spiny cactus hook razor rusty wire splint stab barbed nail tack bristle edge point"),
    ("venom", "venom poison toxic snake serpent viper cobra spider scorpion hemlock arsenic nightshade bite "
              "fang sting antidote potion vial deadly lethal sickly bitter cyanide adder asp mamba tarantula "
              "wasp hornet jellyfish"),
    ("hunger", "hunger starve famine greed crave thirst empty gnaw devour swallow gorge greedy feast ravenous "
               "appetite craving desire want need beg scavenge scrap crumb bone bare barren dry parched "
               "withered stomach"),
    ("beast", "beast wolf bear lion tiger panther jackal hyena vulture raven crow rat bat boar bull jaws "
              "monster dragon ogre troll goblin creature brute savage feral prowl snarl growl roar maw"),
    ("hunt", "hunt hunter prey stalk chase trap snare net bait arrow bow spear rifle trigger aim target track "
             "trail scent hound pursuit ambush capture catch cornered quarry predator falcon hawk lure"),
    ("knife", "knife blade dagger sword axe hatchet cleaver sabre scalpel razor edge steel slash slice carve "
              "cut sever stab pierce gash wound sharpen whetstone hilt sheath cutlass machete stiletto "
              "scythe sickle"),
    ("war", "war battle soldier army cannon bullet bomb grenade tank trench helmet shield armour siege "
            "invasion conquest enemy rifle march fortress general captain troops weapon gunfire combat "
            "attack retreat surrender victory"),
    ("ruin", "ruin rubble wreck collapse crumble decay broken shattered abandoned derelict empty ghost ghostly "
             "ashes debris fallen forgotten neglect desolate lonely haunted remains relic dust cobweb "
             "rotten splintered scorched deserted"),
    ("rot", "rot mould fungus slime sludge mud filth stench reek putrid fester rancid sour maggot worm "
            "decompose mildew moss swamp bog marsh sewer drain garbage waste grub leech slug damp rotting"),
    ("bone", "bone skull skeleton rib spine jaw tooth teeth marrow fossil femur claw knuckle socket hollow "
             "brittle bleached ivory carcass corpse cadaver crypt catacomb relic remains pallid gaunt bony "
             "skeletal"),
    ("blood", "blood bleed vein artery heartbeat pulse crimson scarlet red ruby stain wound gore clot drip "
              "drop pool spill vampire bite fang sacrifice ritual altar dagger mark bruise bloody bloodied "
              "sanguine"),
    ("grave", "grave tomb coffin casket funeral mourner widow wreath headstone epitaph cemetery churchyard "
              "burial bury buried shroud hearse requiem lament grief sorrow weep tears farewell mourning "
              "vigil dirge undertaker"),
    ("dread", "dread fear terror horror panic scream shriek nightmare haunt phantom spectre ghoul demon devil "
              "curse hex doom omen dread fright shudder tremble creeping gloom eerie uncanny sinister "
              "menacing dreadful"),
    ("void", "void nothing nowhere abyss chasm emptiness oblivion silence darkness endless vacuum zero null "
             "vanish fade gone lost forgotten erase absence numb cold black deep bottomless banshee "
             "eternity never nevermore"),
]
