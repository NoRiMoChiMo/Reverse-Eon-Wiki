# Backups

The island is **backed up every hour** into the world's own folder (`reverseeon_backups/suitcase`).

- The newest **10** are kept; older ones are deleted.
- An hour in which nobody was on the island is skipped, so an idle stretch cannot push out the backup from before
  something went wrong.
- The world keeps running while a backup is written.

## The backup program

At the Computer Suitcase, type `backup`. It lists every backup with when it was taken, its age and its size, and
when the next one is due.

| Key | |
|---|---|
| **N** | Write a backup now |
| **R** | Restore the selected backup. A red panel says what a restore costs and what is kept. **Hold R** for a second and a half, then press **CONFIRM** |
| **C** | Cancel a restore you staged |
| **Esc** | Back to the prompt |

## How a restore works

- In a **single-player** world, the world closes and opens again at once with the island restored.
- On a **server**, the restore is done at the next restart.
- A restore is never done over a running world. The island as it then is is backed up first, so a restore can be undone.

## Who can use it

Only **operators**, or the owner of a single-player world, because a restore turns back every island. Operators can
also use `/reverseeon backup list | now | restore <number> | cancel` when the console cannot be reached.

## Settings

*Suitcase & Island → Backups*: on or off, how often (10 minutes to a day), and how many are kept (1 to 50).
