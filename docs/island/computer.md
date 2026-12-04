# The Computer Suitcase

The island's control terminal: a green-phosphor console in a grey case. It boots, types its report, and waits at a
prompt. **Every control is a command.**

- Type `help` for the list.
- **Tab** completes what is half written; **Up/Down** walk back through what you typed.
- Or click a command in the list on the right, which types it in and runs it. The list shows each setting's state.
- Without the **Master Card** the console says *ACCESS DENIED* (the [Multi Island](multi-island.md) commands still work).

## Commands

| Command | What it does |
|---|---|
| `help` | Lists the commands |
| `status` | The island now: the year, weather and clock, every control, the wheel and the arrival pad, who is on the island, and where every islander stands |
| `weather` | Opens the weather program (below) |
| `weather <sky> [hold]` | Sets the sky directly, e.g. `weather rain` or `weather snow hold` |
| `time follow / day / night` | Holds the island at noon or midnight, or follows the Overworld |
| `log` | Prints the visitor log |
| `reset` | Begins an island reset. Asks twice, and needs the **Reset Card** and its code |
| `backup` | Opens the backup program. See [Backups](backups.md) |
| `invite`, `members`, `rank`, `remove`, `leave`, `island` | Multi Island. See [Multi Island](multi-island.md) |

The console also has the island's other controls: monster spawning, locking the portal, setting your exit point,
and the islanders' walk zones.

## Weather

The island has six skies:

| Sky | |
|---|---|
| **Follow** | The Overworld's weather |
| **Clear** | |
| **Rain** | Eases in and out |
| **Thunder** | Brings lightning |
| **Snow** | Falls on the island whatever its biome |
| **The Storm** | Its rising rain and motes, and nothing else: no Syndrome, no music, nothing taken |

- **HOLD** keeps the sky for half a day (ten minutes), then it follows the Overworld again.
- **LOCK** keeps it until it is changed.

In the program, the skies are listed on the left, with a preview of the island under each on the right. **Enter**
sets the sky. With Multi Island on, each island keeps its own sky.
