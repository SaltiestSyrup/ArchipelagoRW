# Rain World mod compatibility

The majority of Remix mods will work with the Randomizer mod and Archipelago,
but there are a few exceptions and caveats.
Generally, mods that may be problems are:
- Any custom campaigns or regions
- Those which move objects or events around, even if not randomly.
- Those which change existing connections between rooms or regions.
- Custom slugcats can be played in a vanilla campaign using Jolly Co-op, 
as long as the slugcat is able to reach all the campaign's required checks.
- Mods that significantly modify the game such as Rain Meadow or Bingo are not compatible. 

Compatibility may change over time.
Incompatible mods may be supported in future versions.
Mods not listed here are probably compatible.

| Mod                                              | Compatibility | Notes                                                                                                                                                                                                     |
|--------------------------------------------------|---------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| More Slugcats Expansion (Downpour) / The Watcher | Full          | Make sure that the `is_msc_enabled` and `is_watcher_enabled` are set appropriately in the yaml.                                                                                                           |
| Jolly Co-op (Downpour)                           | Full          |                                                                                                                                                                                                           |
| Expedition (Downpour)                            | N/A           | The Archipelago does not work in Expedition mode, but simply having the mod enabled is fine.                                                                                                              |
| Rain Meadow                                      | Incompatible  | The Archipelago has no inbuilt support for online co-op multiplayer via Rain Meadow. Use Jolly Co-op with some remote play service instead.                                                               |
| Echo Room Randomizer                             | Incompatible  | Logic expects all echoes to be found in their normal positions.                                                                                                                                           |
| Enemy Randomizer                                 | Weak          | Food quest and passage check logic relies on knowing where creatures can be found. Logic for these checks will be broken.                                                                                 |
| Gate Karma Randomizer                            | Incompatible  | Logic will either expect gates to have their default karma values, or will override them entirely.                                                                                                        |
| Item Randomizer                                  | Incompatible  |                                                                                                                                                                                                           |
| Iterator Room Randomizer                         | Incompatible  | Logic expects iterators to be found in their normal positions.                                                                                                                                            |
| Lizard Randomizer                                | Incompatible  |                                                                                                                                                                                                           |
| Region Randomizer                                | Incompatible  | Logic expects all region gates to be connected normally.                                                                                                                                                  |
| Room Randomizer                                  | Weak          | Logic does not function if rooms are randomized between regions, but in-region randomization may be partially functional. Have it randomize per-cycle to guarantee all rooms are at some point reachable. |
| Slugcat Randomizer                               | Weak          | Some checks can only be done by certain slugcats.                                                                                                                                                         |

