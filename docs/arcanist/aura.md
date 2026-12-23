# The Arcanist Aura

Every Arcanist has an aura: a short burst of power you can call up often, and now and then the much stronger
**Flow Stage**. There are five auras. Every one gives the same base boons; each adds its own.

## Getting your aura

<div class="re-steps" markdown>

1. **Reach Arcanist Insight I.**
2. **Hold your [Arcanist ID](../items/artifacts/arcanist_id.md) and talk to [Sonetto](../islanders/sonetto.md).**
   Your aura is attuned, and one of the five is rolled for you.
3. **Want another?** Use an [Aura of Arcanum](../items/gear/aura_of_arcanum.md) to roll again. A roll never gives
   back the aura you already wear.

</div>

## Calling it up

**Tap ++r++ fast.** Ten quick taps open the aura; each tap gives a light thump, like a heartbeat, and everyone near
sees the charge gathering on you. Stop tapping and the count falls away again, one tap every 0.3 seconds, so it
takes more than three taps a second. If it cannot open (on cooldown, below Insight I, during the Storm), the first
tap says why.

## What every aura gives

- **+25%** speed, **twice** the health regeneration, and **+3** jump;
- spell power that grows with your level.

## The five auras

| Aura | Rarity | Its own | Flow Stage music |
|---|---|---|---|
| **Arcanist** | Rare | Glyphs (below) | 3:41 |
| **Pyre** | Epic | Fire: Heat and the Backdraft | 3:37 |
| **Rime** | Epic | Ice: Rime, Frozen foes and the Flash Freeze | 4:16 |
| **Gale** | Epic | Wind carrying the basic elements, Gusts and the Vortex | 1:51 |
| **Levin** | Epic | Lightning: Charge, arcs and the Thunderstrike | 3:07 |

### Pyre Aura

- **Fire spells add Heat**, up to 5. Your blows set foes alight.
- **Backdraft:** a fire spell at full Heat draws the air in, then blasts: **6** fire damage within **4.5 blocks**, and
  a shove.
- Fire spell power **+15%**, and you do not burn.
- **Flow Stage:** a burning field round you hurts foes every second, and erupts with each fire spell (3 s fiercer).
  Fire spell power **+40%**, Heat up to 10, and the Backdraft deals **10** within **6.5 blocks**.

### Rime Aura

- **Ice spells lay Rime on you**, up to 3 layers. A hit you take cracks one, and it takes **30%** of the hit.
- **Your blows chill.** Enough cold (100) **freezes** a foe, and a blow on a frozen foe **shatters** it.
- **Flash Freeze:** an ice spell at full Rime freezes all round you.
- Ice spell power **+15%**, water freezes underfoot, and you never freeze.
- **Flow Stage:** a whiteout chills foes every second, and each ice spell raises glacial spikes. Ice spell power
  **+40%**, Rime up to 5, and the Flash Freeze reaches **7 blocks** for **4 s**.

### Gale Aura

- **The wind carries the element of your last basic spell**: fire, ice, lightning or nature. Your blows swirl it
  onto every foe round the one you hit.
- **Basic spells add Gusts**, up to 3. A hit you take spends one, takes **25%** of the hit, and blows the attacker back.
- **Vortex:** a basic spell at full Gusts draws foes in, then flings them.
- Basic spell power **+10%**, no fall damage, and you can **jump again in mid-air**.
- **Flow Stage:** a tempest swirls foes every second and carries **two** elements at once. Basic spell power **+25%**,
  Gusts up to 5, and you can jump twice in mid-air.

### Levin Aura

- **Lightning spells add Charge**, up to 3, and so do hits you take (the static snaps back at the attacker).
- **Your blows arc** from foe to foe, one jump more for each Charge. Wet foes take **50%** more, and arcs reach
  further off them.
- **Thunderstrike:** a lightning spell at full Charge strikes every foe round you, a moment's stun and a shove.
- Lightning spell power **+15%**, and lightning cannot hurt you.
- **Tap forward fast** for up to **+40%** speed; at full speed, foes you pass are shocked.
- **Flow Stage:** a thunderstorm strikes foes every second, and each lightning spell calls a bolt on every foe.
  Lightning spell power **+40%**, Charge up to 5, and the Thunderstrike reaches **8 blocks** for **7** damage.

In a Flow Stage of the Pyre, Rime, Gale or Levin Aura, only spells of its own element gain its boons. Every other
spell can still be cast.

## The Arcanist Aura

The aura gives its buffs for **20 seconds**, then rests for **half a minute**. It shows as fine threads of arcane
light winding round you and three faint glyphs drifting round your chest.

### Glyphs

- **Every third blow you land writes a Glyph**, up to three. A blow is a hit, an arrow or a spell's hit.
- **The Margin.** A hit you take breaks a Glyph, and the Glyph takes **40%** of the hit.
- **The Recitation.** As the aura ends, the Glyphs you kept are read aloud. Each one hurts every hostile within
  **5 blocks** and gives you a Flow point.

## Flow points

Every blow you land, every spell you cast and every blow you take is a **Flow point**. They fill a badge of ten
pips beside your hotbar. A chime tells you when you have all ten.

## The Flow Stage

With ten Flow points, calling up the aura may open a **Flow Stage** instead.

| Try | Chance |
|---|---|
| First | 10% |
| Each miss | +10% to the next (20%, 30% … up to 100%) |
| After a Flow Stage | back to 10% |

- A try spends the ten points either way. A miss gives you the normal 20-second aura, and you wait only
  **5 seconds** before the next try.
- An aura opened with fewer than ten points does not try, and keeps them.

A Flow Stage is the aura at full strength:

- its own music, for as long as its track (see [the five auras](#the-five-auras));
- its own look, and its own field round you (see each aura above);
- a long rest afterwards.

The Arcanist Aura's Flow Stage adds:

- an arcane circle of runes under you, six glyphs circling, lines of script rising round you;
- **Glyphs every second blow**, up to six; the Margin takes **50%**; the Recitation reaches **7 blocks**;
- **Eureka:** every fifth spell is free and cast with **half again its power**. A line of gold script over your
  head says the next spell is a Eureka.

## Matilda's codex

Matilda's [Aura Codex](../islanders/matilda.md#the-aura-codex) shows your aura on two pages: **This aura** (how long it lasts and rests, and what it does) and
**Flow Stage** (your Flow points, the chance of your next try, and what a Flow Stage adds). Press **Tab** or the
arrow keys to turn the page.

Operators can test with `/reverseeon aura flow`, which fills your points and makes the next try sure.
