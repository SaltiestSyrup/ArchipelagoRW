from rule_builder.rules import Rule
from worlds.rain_world.conditions import rule_helpers
from worlds.rain_world.conditions.rule_helpers import Perks


def apply_hardcoded_exceptions(data: dict):
    for dlcstate, dlcstate_data in data.items():
        for region, region_data in dlcstate_data.items():
            for room, room_data in region_data.items():
                for objtype, obj_data in room_data.get("objects", {}).items():

                    # Karma flowers do not spawn for hunter.
                    if objtype == "KarmaFlower":
                        obj_data.setdefault("filter", {"Red"}).update({"Red"})

            # `room_to_region` needs all the `OFFSCREEN`s to be different
            if offscreen_data := region_data.get("OFFSCREEN", {}):
                region_data[f"{region}_OFFSCREEN"] = offscreen_data
                del region_data["OFFSCREEN"]

        if "MSC" in dlcstate:
            # For Inv, these tokens are buried in the cheese.
            dlcstate_data["GW"]["GW_C09"]["shinies"]["BrotherLongLegs"]["filter"].update({"Inv"})
            dlcstate_data["GW"]["GW_C09"]["shinies"]["BrotherLongLegs"]["whitelist"].difference_update({"Inv"})
            dlcstate_data["GW"]["GW_A14"]["shinies"]["RedLizard"]["filter"].update({"Inv"})
            dlcstate_data["GW"]["GW_A14"]["shinies"]["RedLizard"]["whitelist"].difference_update({"Inv"})

            # These require a jetfish jump or similar (and in the LM version they're entirely behind a wall).
            del dlcstate_data["LM"]["LM_E02"]["objects"]["Hazer"]
            del dlcstate_data["SL"]["SL_E02"]["objects"]["Hazer"]

        if "Watcher" in dlcstate:
            # This lizard is caged and not easily killed
            del dlcstate_data["WARD"]["WARD_E06"]["spawners"]["normal"]["GreenLizard"]

hardcoded_room_loc_rules : dict[str, Rule] = {
    "Garbage Wastes - Arena Token - Brother Long Legs":
        rule_helpers.has_perk(Perks.Aquatic) | rule_helpers.not_artificer | rule_helpers.medium | rule_helpers.hard,
    "Garbage Wastes - Arena Token - Red Lizard":
        rule_helpers.has_perk(Perks.Aquatic) | rule_helpers.medium | rule_helpers.hard
        | rule_helpers.artificer | rule_helpers.spearmaster,
    "Shoreline - Arena Token - Jellyfish":
        rule_helpers.can_explosive_jump | rule_helpers.is_agile
        | rule_helpers.medium | rule_helpers.hard,
    "Waterfront Facility - Safari Token":
        rule_helpers.can_explosive_jump | rule_helpers.hard,
    "Farm Arrays - Pearl - LF_west":
        rule_helpers.can_explosive_jump | rule_helpers.is_agile | rule_helpers.saint
        | rule_helpers.medium | rule_helpers.hard,
    "Farm Arrays - Arena Token - FlyLure":
        rule_helpers.can_explosive_jump | rule_helpers.is_agile | rule_helpers.saint
        | rule_helpers.medium | rule_helpers.hard,
    "Farm Arrays - Arena Token - SeedCob":
        rule_helpers.can_explosive_jump | rule_helpers.medium | rule_helpers.hard,
    "Farm Arrays - Pearl - LF_bottom":
        rule_helpers.can_explosive_jump | rule_helpers.medium | rule_helpers.hard,
    "Shoreline - Pearl - SL_chimney":
        rule_helpers.can_explosive_jump | rule_helpers.is_aquatic | rule_helpers.medium | rule_helpers.hard
}