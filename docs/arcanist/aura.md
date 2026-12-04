# The Arcanist Aura

Every Arcanist wears the **Arcanist Aura**. (In 1.1.8 every aura colour was removed; they will be made again.)
Its identity buff is **Haste**.

## Opening it

**Hold R.** A thin bar fills under your crosshair, and in **four seconds** the aura opens. Let go sooner and
nothing is spent. If it cannot open (on cooldown, too low a level, the Storm), the bar flashes red and says why.

## The aura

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

With ten Flow points, holding R may open a **Flow Stage** instead.

| Try | Chance |
|---|---|
| First | 10% |
| Each miss | +10% to the next (20%, 30% … up to 100%) |
| After a Flow Stage | back to 10% |

- A try spends the ten points either way. A miss gives you the normal 20-second aura, and you wait only
  **5 seconds** before the next try.
- An aura opened with fewer than ten points does not try, and keeps them.

A Flow Stage is the aura at full strength:

- its own music, for as long as its track;
- an arcane circle of runes under you, six glyphs circling, lines of script rising round you;
- **Glyphs every second blow**, up to six; the Margin takes **50%**; the Recitation reaches **7 blocks**;
- **Eureka:** every fifth spell is free and cast with **half again its power**. A line of gold script over your
  head says the next spell is a Eureka;
- a long rest afterwards.

## Matilda's codex

Matilda's screen shows your aura on two pages: **This aura** (how long it lasts and rests, and what it does) and
**Flow Stage** (your Flow points, the chance of your next try, and what a Flow Stage adds). Press **Tab** or the
arrow keys to turn the page.

Operators can test with `/reverseeon aura flow`, which fills your points and makes the next try sure.
