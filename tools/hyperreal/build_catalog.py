#!/usr/bin/env python3
"""Build assets/hyperreal/concepts/catalog.json from assets/manifest.json.

Assigns every bestiary creature (92) and item mesh (44) a tailored Image-to-3D
concept prompt (neutral studio lighting, solid neutral background, no pedestal,
no text, clean unoccluded silhouette for Hunyuan3D-2.1 + UniRig), dungeon tier,
rig strategy, and procedural skeletal animation archetype.
"""

from __future__ import annotations

import json
import struct
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = REPO_ROOT / "assets" / "manifest.json"
OUT_CATALOG_PATH = REPO_ROOT / "assets" / "hyperreal" / "concepts" / "catalog.json"


def measure_glb_max_span_m(glb_path: Path, fallback: float = 0.55) -> float:
    if not glb_path.is_file():
        return fallback
    try:
        with glb_path.open("rb") as f:
            hdr = f.read(20)
            clen, ctype = struct.unpack("<II", hdr[12:20])
            if hdr[:4] != b"glTF" or ctype != 0x4E4F534A:
                return fallback
            doc = json.loads(f.read(clen).decode("utf-8", errors="ignore"))
        mn = [1e9, 1e9, 1e9]
        mx = [-1e9, -1e9, -1e9]
        found = False
        for acc in doc.get("accessors", []):
            if acc.get("type") == "VEC3" and "min" in acc and "max" in acc:
                for i in range(3):
                    mn[i] = min(mn[i], float(acc["min"][i]))
                    mx[i] = max(mx[i], float(acc["max"][i]))
                found = True
        if found:
            span = max(mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2])
            if 0.05 <= span <= 5.0:
                return round(span, 3)
    except Exception:
        pass
    return fallback

STUDIO_CREATURE_SUFFIX = (
    "Single isolated full-body 3D dark-fantasy game character asset, Unreal Engine 5 "
    "photorealistic PBR sculpt, ultra-detailed realistic anatomy and weathered textures, "
    "standing cleanly in a balanced symmetrical neutral front-three-quarter pose with "
    "limbs clearly separated from the body for 3D rigging, flat-footed with NO pedestal, "
    "NO plinth, NO ground plane, NO text, NO props floating around it, centered with "
    "generous margin on a pure uniform solid light-neutral gray studio background, "
    "even soft shadowless studio lighting so albedo textures stay clean."
)

STUDIO_FLYING_SUFFIX = (
    "Single isolated full-body 3D dark-fantasy game creature asset, Unreal Engine 5 "
    "photorealistic PBR sculpt, ultra-detailed realistic anatomy and weathered textures, "
    "wings spread wide and symmetrical in a clean mid-flight front-three-quarter pose "
    "with limbs clearly separated for 3D rigging, NO pedestal, NO plinth, NO ground, "
    "NO text, centered with generous margin on a pure uniform solid light-neutral gray "
    "studio background, even soft shadowless studio lighting so albedo textures stay clean."
)

STUDIO_ITEM_SUFFIX = (
    "Single isolated 3D dark-fantasy medieval RPG item prop asset, Unreal Engine 5 "
    "photorealistic PBR game mesh, rich realistic forged steel, weathered hardwood, "
    "aged leather, tarnished gold, and hand-blown glass materials with authentic wear "
    "and craftsmanship, clean front-three-quarter studio product view upright and centered "
    "with generous margin on a pure uniform solid light-neutral gray studio background, "
    "NO pedestal, NO ground shadow, NO text, NO hand holding it, even soft shadowless "
    "studio lighting."
)

# (motion_archetype, rig_strategy, tier, subject_description, is_flying)
CREATURE_SPECS: dict[str, tuple[str, str, str, str, bool]] = {
    # --- Undead & Skeletons ---
    "abfp_skeleton_archer": (
        "biped", "skeletal_unirig", "dl11_25",
        "Ancient yellowed human skeleton archer wearing corroded iron pauldrons, tattered dark hood, and leather quiver on back, standing upright in A-pose holding a weathered yew recurve bow at its side",
        False,
    ),
    "abfp_archlich": (
        "biped", "skeletal_unirig", "dl51_100",
        "Terrifying ancient archlich necromancer king, desiccated mummified skeletal skull crowned with jagged blackened iron diadem, glowing cyan eye sockets, tattered royal obsidian and tarnished gold cathedral vestments, gripping an ornate bone-and-obsidian scepter",
        False,
    ),
    "abfp_lich": (
        "biped", "skeletal_unirig", "dl26_50",
        "Sinister undead lich sorcerer with gaunt desiccated skull face, faint spectral violet eyes, decaying embroidered dark purple monastic robes, rusted silver chains, and gnarled bone wizard staff held at side",
        False,
    ),
    "kaykit_skeleton_warrior": (
        "biped", "skeletal_unirig", "dl0_10",
        "Hyper-realistic ancient human skeleton warrior in rusted corroded chainmail hauberk, dented iron kettle helm, weathered bone ribs, holding a notched iron broadsword in right hand and scarred wooden-and-iron round shield in left",
        False,
    ),
    "kaykit_skeleton_mage": (
        "biped", "skeletal_unirig", "dl11_25",
        "Undead skeletal revenant mage draped in moth-eaten dark crimson hood and rotting leather robes with bone fetishes, clutching a twisted charred ash wand at its side",
        False,
    ),
    "kaykit_skeleton_minion": (
        "biped", "skeletal_unirig", "dl0_10",
        "Gaunt barrow wight skeleton infantryman wrapped in burial linen shreds and corroded bronze greaves, gripping a rusted short gladius sword",
        False,
    ),
    "kaykit_skeleton_rogue": (
        "biped", "skeletal_unirig", "dl11_25",
        "Agile skeletal undead stalker dressed in rotting blackened leather brigandine and ragged cowl, holding two curved rusty iron daggers at its sides",
        False,
    ),
    "abfp_vampire": (
        "biped", "skeletal_unirig", "dl26_50",
        "Aristocratic dark-fantasy vampire lord with pale gaunt sculpted face, sharp fangs, crimson eyes, high-collared weathered black velvet and burgundy brocade gothic coat with bat-wing mantle and long clawed hands",
        False,
    ),
    "cc0_zombie": (
        "biped", "skeletal_unirig", "dl0_10",
        "Decaying medieval dungeon zombie corpse with mottled gray-green necrotic skin, exposed tendons, tattered muddy peasant rags, hunched slightly with arms outstretched slightly forward",
        False,
    ),
    "quaternius_creep": (
        "biped", "skeletal_unirig", "dl11_25",
        "Horrifying hunched crypt ghoul flesh-crawler with pallid sinewy stretched skin, prominent ribcage, elongated clawed forearms, jagged fanged jaw, wearing only rotting loincloth shreds",
        False,
    ),
    "abfp_spirit": (
        "tentacle_multi", "skeletal_unirig", "dl0_10",
        "Haunting spectral dungeon banshee ghost formed of tattered translucent pale-blue burial shroud robes, hollow weeping skull-like visage, wispy trailing lower ectoplasm tendrils",
        True,
    ),
    # --- Dragons & Drakes ---
    "cc0_baby_dragon": (
        "winged_dragon", "skeletal_unirig", "dl0_10",
        "Fierce realistic young dark-fantasy hatchling dragon, quadrupedal reptilian body covered in overlapping matte charcoal-bronze scales, bony head horns, leathery veined bat-like wings spread open, clawed feet and spiked tail",
        False,
    ),
    "cc0_wyvern": (
        "winged_dragon", "skeletal_unirig", "dl26_50",
        "Formidable photorealistic two-legged winged wyvern drake with razor-sharp hooked beak-jaw, massive leathery scarred bat wings tipped with talons, armored slate-olive scales, and barbed venomous stinger tail",
        False,
    ),
    "cc0_dragon": (
        "winged_dragon", "skeletal_unirig", "dl26_50",
        "Colossal hyper-realistic ancient medieval fire dragon, muscular four-legged armored reptilian body with weathered crimson-obsidian osteoderm plates, swept jagged horns, huge tattered leathery wings spread symmetrically, long spiked tail",
        False,
    ),
    "cc0_crystal_dragon": (
        "winged_dragon", "skeletal_unirig", "dl51_100",
        "Majestic hyper-realistic ancient crystal wyrm dragon whose scales and dorsal spines are faceted translucent quartz and prism amethyst plates over pale silver-white reptilian hide, wide crystalline-ribbed wings spread symmetrically",
        False,
    ),
    "abfp_hydra": (
        "tentacle_multi", "skeletal_unirig", "dl26_50",
        "Monstrous five-headed swamp hydra beast, heavy scarred dark olive-green armored crocodilian torso, four thick clawed pillar legs, thick tail, and five serpentine horned dragon-like necks fanning cleanly apart",
        False,
    ),
    "cc0_hydra": (
        "winged_dragon", "skeletal_unirig", "dl26_50",
        "Mythological dark-fantasy chimera monster with muscular scarred lion body, matted mane, eagle-like leathery wings spread wide, secondary horned goat head rising from shoulders, and coiled venomous serpent tail",
        False,
    ),
    # --- Reptiles, Amphibians & Serpents ---
    "abfp_naga": (
        "serpent", "skeletal_unirig", "dl0_10",
        "Hyper-realistic dark-fantasy serpent naga warrior, muscular pale-scaled humanoid upper torso with weathered bronze bracers, reptilian crest and fanged maw holding a curved iron scimitar, seamless lower body of a massive thick coiled emerald-black python tail",
        False,
    ),
    "abfp_cobra": (
        "serpent", "skeletal_unirig", "dl0_10",
        "Giant venomous king cobra dungeon serpent reared upright in strike posture with wide flared ribbed hood, intricate matte dark olive and bronze scales, open fanged jaws, muscular coiled lower body",
        False,
    ),
    "abfp_frog": (
        "quadruped", "skeletal_unirig", "dl0_10",
        "Giant monstrous mottled cavern bullfrog with wet bumpy olive-and-rust warty skin, bulbous amber slit-pupil eyes, thick muscular crouched hind legs and webbed toes",
        False,
    ),
    "cc0_reptile_croc": (
        "quadruped", "skeletal_unirig", "dl0_10",
        "Armored dark-fantasy subterranean rock salamander lizard with rough volcanic charcoal scales, glowing ember-orange dorsal blotches, heavy clawed splayed legs and thick ridged tail",
        False,
    ),
    "abfp_basilisk": (
        "quadruped", "skeletal_unirig", "dl11_25",
        "Deadly six-legged subterranean stone basilisk lizard covered in jagged slate-gray armored osteoderm plates, crowned bony crest, glowing pale petrifying yellow eyes, serrated spine and clubbed tail",
        False,
    ),
    # --- Aberrations, Oozes, Eyes & Fungi ---
    "abfp_beholder": (
        "tentacle_multi", "skeletal_unirig", "dl26_50",
        "Nightmarish subterranean eye tyrant beholder orb, leathery veined bruised-violet spherical flesh body, one enormous bloodshot central reptilian eye, gaping fang-filled maw below, and eight distinct writhing eyestalks radiating cleanly upward and outward",
        True,
    ),
    "abfp_floating_eye": (
        "static_wpo", "wpo_shader", "dl0_10",
        "Eerie photorealistic giant floating subterranean eyeball monster, glistening translucent bloodshot sclera with realistic crimson capillaries, vivid hypnotizing amber-gold iris, trailing damp fleshy optic nerve tendrils underneath",
        True,
    ),
    "abfp_vortex": (
        "static_wpo", "wpo_shader", "dl11_25",
        "Sculpted dark-fantasy arcane elemental cyclone vortex entity shaped like a solid swirling funnel of jagged crystalline energy shards, crackling pale-blue lightning arcs, and glowing runic core debris",
        True,
    ),
    "abfp_gelatinous_cube": (
        "static_wpo", "wpo_shader", "dl11_25",
        "Menacing dungeon gelatinous cube ooze monster, translucent wet pale-emerald acidic slime block with organic rippling edges, trapped air bubbles, and a partially dissolved human skull, rusted sword, and rib bones suspended inside",
        False,
    ),
    "abfp_slime_jelly": (
        "static_wpo", "wpo_shader", "dl0_10",
        "Disgusting glistening subterranean icky-thing ooze jelly mound, viscous undulating wet amber-green protoplasm with bulbous pseudopods, mucus sheen, and tiny trapped cavern pebbles",
        False,
    ),
    "abfp_mushroom_patch": (
        "static_wpo", "wpo_shader", "dl0_10",
        "Cluster of sinister giant subterranean dungeon toadstool mushrooms with spotted fleshy crimson-violet caps, ribbed pale gills, thick gnarled stalks, and subtle luminescent spore nodules",
        False,
    ),
    "abfp_mold": (
        "static_wpo", "wpo_shader", "dl0_10",
        "Hostile creeping subterranean dungeon fungus mold mass, thick velvety encrusted mat of organic sulfur-yellow and rotten-green lichen tendrils, bulbous spore sacs, and fibrous fungal mycelium",
        False,
    ),
    "abfp_worm_mass": (
        "static_wpo", "wpo_shader", "dl0_10",
        "Writhing tangled subterranean dungeon worm mass composed of dozens of glistening segmented pale-pink and muddy-brown giant blind cave worms knotted into a pulsing organic heap",
        False,
    ),
    "abfp_mind_flayer": (
        "biped", "skeletal_unirig", "dl26_50",
        "Sinister dark-fantasy illithid mind flayer aberration, tall gaunt humanoid with wet mauve cephalopod head, four distinct tapering face tentacles hanging cleanly down, bulbous white eyes, high-collared ornate black-and-bronze eldritch robes",
        False,
    ),
    "abfp_quylthulg": (
        "static_wpo", "wpo_shader", "dl26_50",
        "Bizarre pulsing subterranean quylthulg fleshy eldritch mound, grotesque knotted mass of wet mottled crimson-and-violet brain-like meat folds, pulsing veins, and glowing psychic crystalline nodes",
        False,
    ),
    "cc0_horror_monster": (
        "quadruped", "skeletal_unirig", "dl51_100",
        "Lovecraftian eldritch shoggoth horror abomination, hulking asymmetric muscular dark-flesh beast bristling with clustered wet eyes, jagged rib-like bone spines, and powerful clawed limbs",
        False,
    ),
    "cc0_kraken": (
        "tentacle_multi", "skeletal_unirig", "dl26_50",
        "Terrifying subterranean lake watcher kraken cephalopod with mottled dark slate-crimson bulbous mantle head, fierce glowing amber eyes, sharp hooked beak, and eight massive sucker-lined muscular tentacles fanned cleanly outward",
        False,
    ),
    "kk_creeping_coins": (
        "static_wpo", "wpo_shader", "dl0_10",
        "Living dungeon mimic swarm of creeping antique gold, silver, and tarnished copper medieval coins piled into a jagged predatory mound with tiny bronze spider-like metallic coin tendrils along the edges",
        False,
    ),
    "cc0_mimic": (
        "static_wpo", "wpo_shader", "dl11_25",
        "Hyper-realistic dark-fantasy treasure chest mimic monster, heavy iron-banded weathered oak chest gaping wide open to reveal rows of glistening curved bone teeth, dark fleshy interior gums, and a thick coiled purple tongue",
        False,
    ),
    # --- Insects & Arachnids ---
    "abfp_ant": (
        "arachnid_insect", "skeletal_unirig", "dl0_10",
        "Giant subterranean soldier ant monster with glossy armored chitinous dark mahogany-red segmented head, thorax, and abdomen, massive serrated crushing mandibles, curved antennae, and six distinct jointed insect legs",
        False,
    ),
    "abfp_centipede": (
        "serpent", "skeletal_unirig", "dl0_10",
        "Horrifying giant dungeon armored centipede with glossy segmented bronze-black chitin plates, venomous pincer jaws, long swept antennae, and rows of distinct orange-brown jointed legs splayed cleanly sideways",
        False,
    ),
    "abfp_louse_beetle": (
        "arachnid_insect", "skeletal_unirig", "dl0_10",
        "Giant armored dungeon cavern beetle and tick monster with scarred iridescent dark charcoal carapace shell, wicked forward-curving mandibles, and six sturdy hooked legs clearly separated",
        False,
    ),
    "cc0_hornet": (
        "winged_avian", "skeletal_unirig", "dl0_10",
        "Giant monstrous dungeon hornet wasp with bold weathered black-and-ochre banded armored abdomen, sharp curved venomous stinger, multifaceted compound eyes, six folded insect legs, and translucent veined wings spread wide",
        True,
    ),
    "abfp_scorpion": (
        "arachnid_insect", "skeletal_unirig", "dl11_25",
        "Massive dark-fantasy armored cave scorpion with segmented obsidian-and-rust chitin carapace, two huge serrated crushing pincer claws spread forward, eight distinct jointed arachnid legs, and high arched venomous stinger tail",
        False,
    ),
    "cc0_spider": (
        "arachnid_insect", "skeletal_unirig", "dl0_10",
        "Terrifying giant dungeon cave spider with bristly coarse dark-charcoal hairs, bloated mottled venom-marked abdomen, glistening cluster of eight dark glossy eyes, dripping fangs, and eight long clearly separated jointed legs",
        False,
    ),
    # --- Birds, Bats & Flying Myths ---
    "cc0_vampire_bat": (
        "winged_avian", "skeletal_unirig", "dl0_10",
        "Giant grotesque cavern vampire bat with matted dark-brown furred body, snarling leaf-nosed fanged muzzle, pointed ears, clawed feet, and wide tattered leathery veined wings spread cleanly open",
        True,
    ),
    "cc0_raven": (
        "winged_avian", "skeletal_unirig", "dl0_10",
        "Ominous giant black dungeon crow of Durthang with glossy ruffled midnight-black plumage, scarred heavy hooked dark beak, fierce obsidian eyes, talons, and broad feathered wings spread symmetrically",
        True,
    ),
    "cc0_eagle": (
        "winged_avian", "skeletal_unirig", "dl11_25",
        "Majestic fierce giant mountain war eagle with detailed golden-brown layered plumage, sharp hooked amber beak, powerful scaled yellow talons, and wide feathered wings spread symmetrically",
        True,
    ),
    "cc0_phoenix": (
        "winged_avian", "skeletal_unirig", "dl51_100",
        "Magnificent dark-fantasy immortal firebird phoenix with razor-detailed burnished crimson, gold, and ember-tipped feathers, regal head crest, long streaming tail plumes, and massive wings spread wide",
        True,
    ),
    "abfp_harpy": (
        "winged_biped", "skeletal_unirig", "dl0_10",
        "Fierce dark-fantasy winged harpy monster with gaunt feral pale woman upper torso, disheveled windswept dark hair, hooked avian eagle talons for feet, and enormous layered gray-white feathered wings spread wide from her back",
        False,
    ),
    "cc0_griffin": (
        "winged_dragon", "skeletal_unirig", "dl26_50",
        "Noble hyper-realistic war griffin with feathered golden eagle head, sharp hooked beak, fierce amber eyes, powerful tawny muscular lion body, four clawed limbs, and sweeping feathered wings spread open",
        False,
    ),
    "cc0_gargoyle": (
        "winged_biped", "skeletal_unirig", "dl11_25",
        "Weathered living granite cathedral gargoyle demon carved from cracked moss-stained gray stone, crouched muscular horned humanoid body, jagged fangs, clawed hands, and heavy angular stone bat wings spread open",
        False,
    ),
    # --- Beasts & Vermin ---
    "cc0_house_cat": (
        "quadruped", "skeletal_unirig", "dl0_10",
        "Sleek feral alley wild cat with bristled dark tabby-black fur, notched ear, intense pale-green eyes, arched lithe body, four distinct paws and curved tail",
        False,
    ),
    "cc0_town_dog": (
        "quadruped", "skeletal_unirig", "dl0_10",
        "Scruffy mangy medieval town stray mongrel dog with matted dirty brown-and-tan fur, alert torn ears, scarred snout, lean ribs, standing cleanly on four legs",
        False,
    ),
    "cc0_mouse": (
        "quadruped", "skeletal_unirig", "dl0_10",
        "Gritty oversized dungeon cavern field mouse with coarse gray-brown fur, pink twitching ears, dark beady eyes, sharp front incisors, tiny clawed paws and long scaly pink tail",
        False,
    ),
    "cc0_giant_rat": (
        "quadruped", "skeletal_unirig", "dl0_10",
        "Vicious giant sewer dungeon rat with patchy scarred coarse gray-brown fur, glowing red eyes, bared yellowed fangs, arched hunched back, clawed feet and thick scaly tail",
        False,
    ),
    "cc0_fox": (
        "quadruped", "skeletal_unirig", "dl0_10",
        "Lean feral red-rust cavern jackal fox with sharp pointed ears, alert amber eyes, bushy dark-tipped tail, standing cleanly on four slender legs",
        False,
    ),
    "cc0_wolf": (
        "quadruped", "skeletal_unirig", "dl0_10",
        "Fierce battle-scarred dark-fantasy dire wolf with thick shaggy charcoal-and-silver winter pelt, snarling bared white fangs, piercing yellow eyes, muscular four-legged hunting stance",
        False,
    ),
    "cc0_sabertooth": (
        "quadruped", "skeletal_unirig", "dl11_25",
        "Massive prehistoric dark-fantasy saber-toothed cave panther tiger with scarred dusky tawny-striped coat, two huge curved ivory upper canine fangs, heavy muscular shoulders and clawed paws",
        False,
    ),
    "cc0_bear": (
        "quadruped", "skeletal_unirig", "dl0_10",
        "Enormous scarred subterranean grizzly cave bear with thick matted dark-brown shaggy fur, broad humped shoulders, snarling jaws, and massive clawed paws planted firmly on all fours",
        False,
    ),
    "cc0_mammoth": (
        "quadruped", "skeletal_unirig", "dl26_50",
        "Colossal ancient war oliphaunt woolly mammoth draped in scarred weathered leather war trappings, thick coarse dark chestnut fur, massive sweeping curved ivory tusks, and muscular trunk",
        False,
    ),
    "cc0_unicorn": (
        "quadruped", "skeletal_unirig", "dl26_50",
        "Majestic battle-hardened dark-fantasy silver-white war unicorn stallion with braided flowing mane, sculpted spiraled pearl-ivory forehead horn, muscular equine anatomy and feathered fetlocks",
        False,
    ),
    "cc0_spirit_stag": (
        "quadruped", "skeletal_unirig", "dl11_25",
        "Regal ancient forest giant elk stag with weathered dark-brown winter coat, tall branching mossy bone antlers, proud muscular neck and slender hooved legs",
        False,
    ),
    "cc0_gorilla": (
        "biped", "skeletal_unirig", "dl11_25",
        "Ferocious giant silverback cavern ape beast with heavy weathered black-and-silver coarse fur, massive muscular shoulders, scarred snarling fanged face, standing semi-upright with heavy knuckles",
        False,
    ),
    "cc0_auroch": (
        "biped", "skeletal_unirig", "dl26_50",
        "Towering hyper-realistic labyrinth minotaur warrior with massive horned bull head, brass nose ring, scarred muscular bronze-brown humanoid torso, tattered war kilt, cloven hooves, gripping a notched iron greataxe at side",
        False,
    ),
    "cc0_werewolf": (
        "biped", "skeletal_unirig", "dl11_25",
        "Terrifying hulking dark-fantasy lycanthrope werewolf standing upright on digitigrade wolf legs, shaggy matted dark-gray fur, snarling elongated wolf head with bared fangs, massive clawed forearms and torn trousers",
        False,
    ),
    # --- Kobolds, Yeeks, Orcs & Goblinoids ---
    "abfp_kobold": (
        "biped", "skeletal_unirig", "dl0_10",
        "Gritty dark-fantasy dog-headed dungeon kobold scavenger, hunched lean scaly-furred brownish body with mangy canine snout, ragged leather scraps, holding a jagged rusty iron dagger at its side",
        False,
    ),
    "abfp_kobold_shaman": (
        "biped", "skeletal_unirig", "dl0_10",
        "Sinister kobold witch-doctor shaman with feral canine-reptilian snout, bone skull necklace, tattered feathered ritual cloak, holding a crooked skull-topped wooden fetish staff at its side",
        False,
    ),
    "abfp_kobold_archer": (
        "biped", "skeletal_unirig", "dl0_10",
        "Lean cunning kobold dungeon scout archer with tattered leather chest wrap, stitched fur belt, bone-tipped quiver on back, holding a rough recurve shortbow at its side",
        False,
    ),
    "abfp_yeek": (
        "biped", "skeletal_unirig", "dl0_10",
        "Wretched subterranean cave yeek creature resembling a frail hairless hunched pale-blue-gray goblinoid scavenger with oversized pointed ears, bulging watery yellow eyes, patched muddy loincloth, gripping a wooden cudgel",
        False,
    ),
    "quaternius_orc": (
        "biped", "skeletal_unirig", "dl0_10",
        "Brutal Tolkien-inspired dark-fantasy dungeon cave orc snaga warrior with scarred olive-ash skin, prominent underbite tusks, crude riveted iron breastplate and tattered furs, gripping a jagged iron cleaver scimitar",
        False,
    ),
    "abfp_uruk_captain": (
        "biped", "skeletal_unirig", "dl11_25",
        "Towering heavily-armored black-skinned uruk-hai orc war captain in scarred jagged forged steel plate armor, horned iron war helmet, crimson tattered war cape, holding a heavy serrated broadsword at side",
        False,
    ),
    # --- Trolls, Ogres, Giants, Yeti, Golem & Ent ---
    "abfp_troll": (
        "biped", "skeletal_unirig", "dl11_25",
        "Hulking grotesque dark-fantasy cavern stone troll with thick cracked mossy gray-green warty hide, heavy stooped shoulders, tusked brutal jaw, ragged hide loincloth, gripping a massive iron-banded oak club",
        False,
    ),
    "abfp_ogre": (
        "biped", "skeletal_unirig", "dl11_25",
        "Massive pot-bellied dark-fantasy dungeon ogre brute with scarred ruddy weathered skin, jagged tusks, crude leather butcher apron and iron shoulder pad, holding a spiked wooden war maul",
        False,
    ),
    "quaternius_blue_demon": (
        "biped", "skeletal_unirig", "dl11_25",
        "Ferocious muscular two-headed or horned blue-skinned abyssal ettin ogre brute wearing rusted iron chains and battle-scarred bone pauldrons, gripping a heavy iron warhammer",
        False,
    ),
    "abfp_giant": (
        "biped", "skeletal_unirig", "dl26_50",
        "Colossal weathered dark-fantasy hill and stone giant titan with craggy bearded ancient face, rugged pelts, thick riveted bronze belt, carved granite-and-iron greatclub resting at side",
        False,
    ),
    "cc0_yeti": (
        "biped", "skeletal_unirig", "dl0_10",
        "Massive snow-covered frost-cavern yeti beast with thick matted ice-white shaggy fur, frost-rimed blue-gray craggy ape face, curved dark claws and heavy muscular forearms",
        False,
    ),
    "abfp_umber_hulk": (
        "biped", "skeletal_unirig", "dl11_25",
        "Monstrous armored subterranean umber hulk burrowing beast, towering insectoid-muscular torso plated in cracked chitinous dark-umber rock scales, four compound eyes, massive iron-hard digging mandibles and huge shovel-clawed arms",
        False,
    ),
    "cc0_stone_golem": (
        "biped", "skeletal_unirig", "dl11_25",
        "Imposing ancient dungeon stone golem automaton sculpted from massive cracked weathered granite blocks bound with tarnished bronze runes and iron rivets, faint glowing amber rune core in chest",
        False,
    ),
    "cc0_forest_monster": (
        "biped", "skeletal_unirig", "dl11_25",
        "Ancient gnarled dark-fantasy living ent treant guardian formed of deeply furrowed oak bark, twisted root legs, mossy shoulders, ancient stern wooden face, and branching wooden arms with sparse dark leaves",
        False,
    ),
    # --- Demons, Balrog & Morgoth ---
    "quaternius_demon": (
        "winged_biped", "skeletal_unirig", "dl0_10",
        "Malevolent lesser dungeon imp tengu demon with sinewy scorched crimson-black skin, swept curved goat horns, barbed spade tail, wicked claws, and leathery tattered bat wings spread cleanly open",
        False,
    ),
    "abfp_greater_demon": (
        "winged_biped", "skeletal_unirig", "dl26_50",
        "Terrifying abyssal pit-fiend greater demon lord with towering muscular charred obsidian-crimson anatomy, curved ram horns, jagged spine ridges, huge scarred bat wings spread wide, wielding a blackened runic greatsword",
        False,
    ),
    "abfp_balrog": (
        "winged_biped", "skeletal_unirig", "dl51_100",
        "Legendary towering dark-fantasy shadow-and-flame balrog demon with cracked volcanic basalt-charred muscular body glowing with molten magma fissures inside the cracks, swept obsidian horns, vast smoky leathery shadow-wings, holding a fiery jagged greatsword at side",
        False,
    ),
    "abfp_morgoth": (
        "biped", "skeletal_unirig", "dl51_100",
        "Supreme dark lord Morgoth tyrant towering in terrifying jagged blackened gothic iron full-plate armor, crowned with an imposing forged black-iron crown set with three blazing luminous Silmaril white-gold jewels, dark tattered battle mantle, gripping the colossal iron warhammer Grond at his side",
        False,
    ),
    # --- Town & Dungeon Humanoids ---
    "abfp_townsfolk": (
        "biped", "skeletal_unirig", "dl0_10",
        "Gritty realistic medieval town peasant beggar in patched worn brown-and-gray coarse wool tunic, frayed rope belt, worn leather boots, weathered lined face with stubble, standing naturally in A-pose",
        False,
    ),
    "abfp_apprentice": (
        "biped", "skeletal_unirig", "dl0_10",
        "Young medieval arcane novice apprentice mage in simple worn slate-blue hooded linen robe, stitched leather satchel and scroll case at belt, holding a modest carved wooden apprentice staff at side",
        False,
    ),
    "abfp_priest": (
        "biped", "skeletal_unirig", "dl0_10",
        "Battle-hardened medieval cathedral battle-priest cleric wearing tarnished bronze-trimmed chainmail under weathered ivory-and-burgundy monastic tabard, holding a flanged steel mace at side",
        False,
    ),
    "abfp_sorcerer": (
        "biped", "skeletal_unirig", "dl11_25",
        "Formidable weathered medieval archmage sorcerer draped in richly embroidered heavy midnight-indigo and tarnished gold layered vestments, hooded mantle, holding a tall twisted crystal-crowned rune staff at side",
        False,
    ),
    "kaykit_mage": (
        "biped", "skeletal_unirig", "dl0_10",
        "Dark-fantasy medieval hedge witch and dark mage wearing weathered charcoal hooded wool robes, leather spellbook pouch and herb vials at waist, gripping a gnarled twisted oak staff at side",
        False,
    ),
    "abfp_archer": (
        "biped", "skeletal_unirig", "dl0_10",
        "Realistic medieval woodland ranger scout archer wearing weathered forest-green hooded cloak over boiled leather armor, forearm bracers, quiver of feathered arrows on back, holding a carved yew longbow at side",
        False,
    ),
    "abfp_soldier": (
        "biped", "skeletal_unirig", "dl0_10",
        "Scarred medieval mercenary man-at-arms soldier wearing dented steel half-plate cuirass over rusted chainmail hauberk, open steel sallet helm, weathered leather boots, holding a notched broadsword at side",
        False,
    ),
    "kaykit_knight": (
        "biped", "skeletal_unirig", "dl11_25",
        "Imposing dark-fantasy paladin knight champion clad in battle-scarred engraved fluted steel full-plate armor, visored armet helmet, tattered heraldic surcoat, gripping a longsword and kite shield at sides",
        False,
    ),
    "kaykit_barbarian": (
        "biped", "skeletal_unirig", "dl0_10",
        "Muscular battle-scarred northern barbarian berserker draped in heavy coarse wolf pelt over studded leather straps, braided beard, heavy iron bracers, gripping a notched iron battleaxe at side",
        False,
    ),
    "kaykit_rogue_hooded": (
        "biped", "skeletal_unirig", "dl0_10",
        "Sinister hooded medieval guild assassin thief clad in layered dark weathered black-brown leather cloak, face half-shadowed by cowl, utility belt, holding two sleek dark iron daggers at sides",
        False,
    ),
    "kaykit_rogue": (
        "biped", "skeletal_unirig", "dl0_10",
        "Gruff medieval dungeon cutthroat bandit ruffian wearing scarred studded leather jerkin, wool scarf, leather boots, holding a battered iron club-mace and belt dirk at sides",
        False,
    ),
}

ITEM_SPECS: dict[str, tuple[str, str]] = {
    "abfp_sling": ("dl0_10", "Medieval braided rawhide leather shepherd combat sling with stitched leather stone pouch and brass toggle loop"),
    "abfp_crossbow": ("dl0_10", "Heavy medieval steel-prod military crossbow with dark oiled walnut stock, brass trigger nut, iron stirrup, and taut hemp bowstring"),
    "abfp_bolts": ("dl0_10", "Bundle of six medieval steel-tipped crossbow quarrels tied with leather twine, dark hardwood shafts and weathered parchment fletching"),
    "abfp_whip": ("dl0_10", "Coiled medieval braided bullhide leather combat whip with wire-wrapped hardwood handle and brass pommel cap"),
    "abfp_flail": ("dl11_25", "Brutal medieval iron spiked morningstar ball-and-chain war flail with forged iron links and leather-wrapped ash handle"),
    "abfp_robe": ("dl0_10", "Folded-upright draped medieval wizard linen-and-wool hooded traveler robe with weathered embroidered hem and rope sash"),
    "abfp_gems": ("dl0_10", "Cluster of three raw and faceted medieval dungeon gemstones — deep crimson ruby, royal sapphire, and warm amber opal — resting together"),
    "abfp_bottle_drink": ("dl0_10", "Rustic hand-blown dark-amber medieval tavern ale bottle sealed with dripping red wax and twine around the neck"),
    "abfp_slime_mold": ("dl0_10", "Edible glowing subterranean Angband dungeon slime mold fungus delicacy, organic lumpy amber-green translucent gelatinous edible truffle"),
    "abfp_projectile_arrow": ("dl0_10", "Single realistic medieval bodkin-point war arrow with forged steel arrowhead, straight ash wood shaft, and barred goose-feather fletching"),
    "abfp_projectile_bolt": ("dl0_10", "Crystalline arcane energy spell bolt shard carved of luminous cyan-white faceted quartz with trailing metallic rune fins"),
    "abfp_torch_hand": ("dl0_10", "Realistic medieval dungeon hand torch with scarred rough-hewn oak wooden handle wrapped in oiled leather grip, forged black-iron brazier cage filled with charred pitch-soaked resin wool"),
    "abfp_phial": ("dl11_25", "Legendary Elvish Phial of Galadriel crystal light artifact — intricate silver filigree cage cradling a tear-shaped luminous starlight glass vial"),
    "abfp_dagger": ("dl0_10", "Medieval forged carbon-steel rondel combat dagger with fuller groove, weathered brass crossguard, wire-wrapped dark leather grip and iron pommel"),
    "abfp_axe": ("dl0_10", "Battle-scarred medieval bearded iron war battleaxe with forged curved steel head, iron langets, and grain-detailed dark ash hardwood haft"),
    "abfp_staff": ("dl0_10", "Tall gnarled ancient oak wizard quarterstaff bound with tarnished bronze rune rings and leather hand grip"),
    "abfp_mace": ("dl0_10", "Heavy medieval six-flanged forged blackened-steel war mace with spiked finial, brass collar rings, and riveted dark hardwood grip"),
    "abfp_scythe": ("dl11_25", "Grim medieval war scythe polearm with long sweeping curved tempered steel reaper blade bolted to a sturdy weathered ash wood pole"),
    "abfp_spear": ("dl0_10", "Medieval winged leaf-bladed steel infantry war spear with iron socket rivets and long oiled ash pole shaft"),
    "abfp_pickaxe": ("dl0_10", "Rugged dwarven dungeon mining pickaxe with heavy forged tempered iron dual pick-and-adze head fitted onto a worn hickory wood handle"),
    "abfp_bow": ("dl0_10", "Traditional English medieval carved yew wood longbow with horn nocks, stitched leather center grip, and taut linen bowstring"),
    "abfp_shot_pouch": ("dl0_10", "Stitched worn brown calfskin leather drawstring sling-bullet pouch overflowing slightly with round cast lead and iron shot pebbles"),
    "abfp_arrows": ("dl0_10", "Tooled dark leather medieval archer back quiver filled with a dozen steel-tipped wooden arrows with weathered white-and-brown feather fletching"),
    "abfp_boots": ("dl0_10", "Pair of sturdy weathered medieval adventurer knee-high leather riding boots with tarnished iron buckles, thick stitched soles, and scuffs"),
    "abfp_gloves": ("dl0_10", "Pair of articulated medieval steel-plated leather combat gauntlets with brass rivets, weathered dark suede palms, and scratched knuckles"),
    "abfp_helm": ("dl0_10", "Battle-dented medieval forged steel nasal barbute war helmet with subtle hammer marks, bronze trim, and worn leather chinstrap"),
    "abfp_crown": ("dl11_25", "Ornate ancient medieval royal dark-fantasy iron-and-gold circlet crown inlaid with dark garnet cabochons and intricate filigree"),
    "abfp_shield": ("dl0_10", "Battle-scarred medieval oak-and-iron heater shield with riveted forged steel rim, iron boss, leather straps, and faded weathered crest"),
    "abfp_cloak": ("dl0_10", "Heavy weathered dark-green wool hooded medieval ranger travel cloak neatly draped upright with tarnished bronze leaf clasp"),
    "abfp_dragon_armor": ("dl26_50", "Legendary dark-fantasy dragon scale mail cuirass crafted from overlapping iridescent dark crimson-obsidian dragon scales riveted over oiled dark leather backing"),
    "abfp_plate_armor": ("dl11_25", "Battle-worn medieval fluted forged steel breastplate cuirass with leather shoulder straps, brass buckles, and subtle sword scratches"),
    "abfp_leather_armor": ("dl0_10", "Rugged medieval boiled-leather brigandine vest armor reinforced with tarnished iron studs, stitched ribs, and worn leather buckle straps"),
    "abfp_amulet": ("dl0_10", "Ornate antique medieval tarnished silver and gold arcane talisman amulet necklace set with a polished glowing emerald cabochon on a heavy chain"),
    "abfp_ring": ("dl0_10", "Intricate engraved medieval forged gold-and-platinum magic signet ring set with a dark multifaceted sapphire gemstone"),
    "abfp_wand": ("dl0_10", "Slender carved dark ebony and brass arcane magic wand etched with fine golden runes and topped with a small faceted crystal tip"),
    "abfp_rod": ("dl11_25", "Heavy arcane dwarven runic metal rod forged of fluted blackened mithril and copper coils with a glowing sapphire core"),
    "abfp_scroll": ("dl0_10", "Aged medieval vellum parchment magic spell scroll rolled with worn wooden dowels, inked arcane script peeking out, bound with a crimson wax seal"),
    "abfp_potion": ("dl0_10", "Hand-blown thick antique glass bulbous medieval alchemist potion flask filled with luminous ruby-crimson liquid, cork stopper sealed with twine"),
    "abfp_flask": ("dl0_10", "Ribbed medieval brass-and-leather encased glass lamp-oil flask with hinged pewter spout cap and hanging belt ring"),
    "abfp_item_mushroom": ("dl0_10", "Single detailed subterranean cavern alchemical mushroom with speckled crimson-brown cap, delicate pale gills, and earthy curved stem"),
    "abfp_food_ration": ("dl0_10", "Medieval adventurer leather-wrapped travel ration bundle with crusty baked hardtack bread loaf, waxed cheese wedge, and twine"),
    "abfp_spellbook": ("dl0_10", "Heavy leather-bound medieval arcane grimoire spellbook with tarnished brass corner guards, raised spine bands, embossed sigil, and iron clasp"),
    "abfp_chest": ("dl0_10", "Sturdy medieval iron-bound aged oak dungeon treasure chest with forged padlock hasp, heavy iron straps, and side carry rings"),
    "abfp_gold_coins": ("dl0_10", "Realistic mound of hammered ancient medieval gold sovereign coins with stamped relief emblems and subtle tarnish"),
}


def main() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    entries = []

    missing_creatures = []
    for c in manifest.get("creatures", []):
        cid = c["id"]
        if cid not in CREATURE_SPECS:
            missing_creatures.append(cid)
            continue
        motion, rig_strategy, tier, desc, is_flying = CREATURE_SPECS[cid]
        suffix = STUDIO_FLYING_SUFFIX if is_flying else STUDIO_CREATURE_SUFFIX
        entries.append({
            "id": cid,
            "category": "creature",
            "tier": tier,
            "rig_strategy": rig_strategy,
            "motion_archetype": motion,
            "is_flying": is_flying,
            "target_height_cm": float(c.get("target_height_cm", 170.0)),
            "rotation_offset": c.get("rotation_offset", [0.0, -90.0, 0.0]),
            "keywords": c.get("keywords", []),
            "concept_image": f"assets/hyperreal/concepts/creatures/{cid}.jpg",
            "mesh_output": f"assets/hyperreal/meshes/creatures/{cid}.glb",
            "raw_mesh_output": f"assets/hyperreal/work/raw_meshes/creatures/{cid}.glb",
            "rigged_mesh_output": f"assets/hyperreal/work/rigged/creatures/{cid}.glb",
            "subject": desc,
            "prompt": f"{desc}. {suffix}",
        })

    missing_items = []
    for it in manifest.get("item_meshes", []):
        iid = it["id"]
        if iid not in ITEM_SPECS:
            missing_items.append(iid)
            continue
        tier, desc = ITEM_SPECS[iid]
        span_m = measure_glb_max_span_m(REPO_ROOT / "assets" / "raw" / it["dest"], fallback=0.55)
        entries.append({
            "id": iid,
            "category": "item",
            "tier": tier,
            "rig_strategy": "static_item",
            "motion_archetype": "static_item",
            "is_flying": False,
            "target_span_m": span_m,
            "entry_name": it.get("entry_name", iid),
            "keywords": it.get("keywords", []),
            "concept_image": f"assets/hyperreal/concepts/items/{iid}.jpg",
            "mesh_output": f"assets/hyperreal/meshes/items/{iid}.glb",
            "raw_mesh_output": f"assets/hyperreal/work/raw_meshes/items/{iid}.glb",
            "subject": desc,
            "prompt": f"{desc}. {STUDIO_ITEM_SUFFIX}",
        })

    if missing_creatures or missing_items:
        raise SystemExit(f"Missing specs! creatures={missing_creatures} items={missing_items}")

    OUT_CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "description": "Hyper-realistic 2D concept & Image-to-3D + UniRig + Blender animation catalog for all Angband First Person creatures (92) and items (44).",
        "counts": {
            "total": len(entries),
            "creatures": sum(1 for e in entries if e["category"] == "creature"),
            "creatures_skeletal": sum(1 for e in entries if e["rig_strategy"] == "skeletal_unirig"),
            "creatures_wpo": sum(1 for e in entries if e["rig_strategy"] == "wpo_shader"),
            "items": sum(1 for e in entries if e["category"] == "item"),
        },
        "assets": entries,
    }
    OUT_CATALOG_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_CATALOG_PATH} -> {payload['counts']}")


if __name__ == "__main__":
    main()
