# Settings

Open the mod's settings from *Mods → Reverse Eon → Config*. They open on **the Regulator**: a Timekeeper's
regulating board, a walnut cabinet framed in brass with its readings in Nixie amber. On a server, the server's
settings decide the rules; your own file only changes how things look and sound for you.

## Using the Regulator

- **Switches are levers**, **numbers ride a brass rail** with a pointer and an amber reading, and **choices are a
  dial**. A reading that changes glows for a moment, with its own sound.
- **Categories** run down the left, with headings inside each. **Search** finds a setting in every category at once:
  just start typing. **Changed** shows only what is not at its default.
- **Server settings** are shown dimmed, with a lock, when you play on someone else's server: only whoever runs the
  world can change them.

| Do this | Keys |
|---|---|
| Choose a setting | ++arrow-up++ / ++arrow-down++ |
| Set it | ++arrow-left++ / ++arrow-right++ (hold ++shift++ for the finest step), or the mouse wheel over it |
| Flip a lever or turn a dial | ++enter++ |
| Put it back to its default | ++delete++ |
| Change category | ++page-up++ / ++page-down++ |
| Search | ++ctrl+f++, or just type |
| Undo | ++ctrl+z++, back to the first change of this visit |

## The categories

| Category | What is there |
|---|---|
| **On screen** | Where and how big the year, the purse, the Storm Almanac, the Euphoria charge bar and the Storm countdown are drawn |
| **Effects** | *Reduce screen motion*, how torn-off pieces rise (*Classic* or *Realistic*), the Tome's cover, how deaths burn away, the Storm's look and its rain, *Hide the Storm's blinding effects*, the umbrella's light, the sketch when crossing to the island |
| **Sound** | The aura's music, and the mod's music and its volume |
| **The Storm** | Where it comes (the Overworld alone, every dimension, or a list), how often and how long, Vertin's extra chance, Storm Syndrome, the arrival strike, time running backwards, forecasts and premonitions, unrest, the Manus and their raids, the debris, the lift (*Buildings torn open within*, *Buildings taken at once* and the rest) |
| **The Flood** | Calling it, under the water, when it ends, and what it does to you. See [The Flood](../storm/flood.md#settings) |
| **Reverse Era** | Turn London on or off (shown once someone has Early Access) |
| **Aura & Arcanist** | The aura's cooldown, the chance of a special roll, EXP from the Storm and from kills, and how spells reach [the Guiding One's Creation](../bestiary/guiding_ones_creation.md) (her whole body, summons, the damage she takes) |
| **Year** | Whether Storms change the year, and the [new-year scene](../storm/index.md#the-new-year) |
| **Suitcase & Island** | Crafting the Tablet, ferrying animals, the arrival pad, portals and fall damage on the island, [Multi Island](../island/multi-island.md), [Backups](../island/backups.md) |
| **Critters** | Whether each creature of the Wild spawns and what it does, the Depth's own creatures, how many critters you may keep, taming, wild critters about, and the [Critter Work Station](../critters/work-station.md) |
| **People & Coin** | **Islanders as 3D models**, for all or one by one; the Quest Board, the Gilded Annuity, coin lost on death, the Tome and the Suitcase on first join, wishes, flowers, talks and the highest bond |
| **Depth of Myth** | What sinks, the current, its creatures, its drops, teleporting, swimming, and Dethys |
| **Su-01вe Flight** | *Steady flight* (for motion sickness), which of mouse and keys roll, inverting pitch, the momentum mouse, sensitivity and smoothing on each axis, banking, automatic righting, the cockpit view, the hand, camera shake, and rain and snow in the face (each on its own switch) |

## Gamerules

| Gamerule | |
|---|---|
| `reverseeonStormDamage` | The Storm's damage, and its arrival strike |
| `reverseeonStormMobs` | The Storm's monsters and the Manus that come with it |
| `reverseeonStormGriefing` | Manus raids on Doves |

## Depth of Myth (server config)

`[depth_of_myth]`: `swimToggle`, `teleportLock`, `teleportLockCreative`, `dethys`, `dethysAt1666`, `dethysStillEscape`.

## Accessibility

- *Reduce screen motion* — screens fade instead of moving.
- *Hide the Storm's blinding effects* — no Blindness, Darkness or Nausea from the Storm.
- Each of the Flood's effects on you can be turned off.
- Vanilla's *Accessibility → Screen Effects* dims the flashes of the Gorgon and Mánagarm (never their warnings).
