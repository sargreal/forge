# POIs whose tile differs from their listing biome (checked 2026-12-11)

Felix placed all POIs and roads by hand in Tiled (done 2026-12-11). With a fixed `worldMap`, a biome's `pointsOfInterest` list only feeds the random generator and the checks (WorldSim `OUTSIDE BIOME`); the game places POIs from the chunk object layers. So these rows are harmless. Membership stays semantic (where the place is in Tolkien). Fix a row only if the painted region under it is wrong.

Gollum's Cave was moved from `emyn_muil` to `misty_mountains` (it sits under the Misty Mountains, next to Goblin-town).

Lake-town stands on the Long Lake (ocean tile) on purpose; a road reaches it.

| Chunk | Place | POI name | Painted tile | Listed in |
| --- | --- | --- | --- | --- |
| chunk_0_2.tmx | Grey Havens | `ME Grey Havens` | eriador | harlindon |
| chunk_0_3.tmx | Harlond | `ME Forlindon Town` | harlindon | forlindon |
| chunk_1_2.tmx | Annúminas | `ME Annuminas` | eriador | arnor |
| chunk_2_1.tmx | Carn Dum | `ME Carn Dum` | arnor | eriador |
| chunk_2_2.tmx | Ranger Camp | `ME North Downs Camp` | eriador | arnor |
| chunk_2_2.tmx | Fornost Ruins | `ME Fornost` | eriador | arnor |
| chunk_2_3.tmx | Dunland Hold | `ME Dunland Town` | dunland | enedwaith |
| chunk_2_4.tmx | Dunlending Hold | `ME Dunlending Hold` | dunland | enedwaith |
| chunk_2_4.tmx | Mountain Cave | `ME Mountain Cave` | ered_nimrais | ered_nimrais_west |
| chunk_3_2.tmx | Troll-hoard | `ME Troll-hoard` | misty_mountains | trollshaws |
| chunk_3_2.tmx | Eagles Eyrie | `ME Eagles Eyrie` | misty_mountains | misty_mountains_north |
| chunk_4_1.tmx | Withered Heath | `ME Withered Heath` | withered_heath | ered_mithrin_east |
| chunk_4_2.tmx | Lake-town | `ME Lake-town` | ocean | wilderland |
| chunk_4_2.tmx | Woodmen-town | `ME Woodmen Town` | mirkwood | mirkwood_south |
| chunk_4_2.tmx | Rhosgobel | `ME Wilderland Town` | mirkwood | wilderland |
| chunk_4_4.tmx | Osgiliath | `ME Osgiliath` | ithilien | gondor |
| chunk_6_2.tmx | Ruined Dwarf-hold | `ME Dwarf Ruin` | iron_hills | withered_heath |
| chunk_6_4.tmx | Orc Camp | `ME Orc Camp Lithui` | ered_lithui | ered_lithui_east |
