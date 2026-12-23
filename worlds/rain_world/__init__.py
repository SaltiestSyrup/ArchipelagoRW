__all__ = ["RainWorldWorld", "RainWorldWebWorld"]

from typing import Mapping, Any, TextIO

from Options import OptionError
from rule_builder.rules import Has
from worlds.AutoWorld import World, WebWorld
from BaseClasses import Tutorial, LocationProgressType, Region
from .game_data.shelters import get_starts, ingame_capitalization, get_default_start
from .game_data.watcher import normal_regions
from .options import RainWorldOptions
from .game_data.general import region_code_to_name, all_regions, passage_proper_names
from .events import get_events
from .regions.classes import room_to_region, RainWorldRegion, RegionData, ConnectionData
from .regions.gates import gates, GateData
from .regions.portals import PortalConnection
from .utils import normalize, flounder2
from .items import RainWorldItem, portal_keys, PortalKeyItemData
from . import regions, locations, options, items
from .game_data.general import prioritizable_passages, passages_all, passages_vanilla, accessible_gates


class RainWorldWebWorld(WebWorld):
    tutorials = [Tutorial(
        "Multiworld Setup Guide",
        "A guide to setting up Rain World for Archipelago.",
        "English",
        "setup_en.md",
        "setup/en",
        ["alphappy"]
    )]
    option_groups = options.option_groups
    rich_text_options_doc = True
    theme = "ocean"
    bug_report_page = "https://github.com/alphappy/ArchipelagoRW/issues"


class RainWorldWorld(World):
    """You are a nomadic slugcat, both predator and prey in a broken ecosystem. Grab your spear and brave the
    industrial wastes, hunting enough food to survive, but be wary— other, bigger creatures have the same plan...
    and slugcats look delicious."""
    game = "Rain World"  # name of the game/world
    options_dataclass = RainWorldOptions  # options the player can set
    options: RainWorldOptions  # typing hints for option results
    topology_present = True  # show path to required location checks in spoiler
    web = RainWorldWebWorld()

    item_name_to_id = items.item_name_to_id
    location_name_to_id = locations.classes.location_map

    item_name_groups = items.item_hints
    location_name_groups = locations.classes.location_hints

    ut_can_gen_without_yaml = True

    def __init__(self, multiworld, player):
        super().__init__(multiworld, player)
        self.location_count = 0
        self.starting_room = 'SU_C04'
        self.start_is_default = True
        self.start_is_connected = False
        self.foodquest_accessibility_flag = 0
        self.selected_sparse_gates = set[str]() # Populated in generate_regions only if Sparse Gates is enabled.

    def generate_early(self) -> None:
        # This is the earliest that the options are available.  Player YAML failures should be tripped here.

        if (gamestate_error := self.options.general_validity_check()) is not None:
            raise OptionError(f"Invalid YAML for {self.player_name}: {gamestate_error}")

        #################################################################
        # STARTING REGION
        self.options.find_starting_region(self.random)
        self.starting_room = self.random.choice(get_starts(self.options))
        self.start_is_default = (self.options.randomize_starting_region == 0) and self.options.starting_scug != "Watcher"

        #################################################################
        # Universal Tracker support - use options from slot data if this is a fake generation
        re_gen_passthrough = getattr(self.multiworld, "re_gen_passthrough", {})
        if re_gen_passthrough and self.game in re_gen_passthrough:
            # Get the passed through slot data from the real generation
            slot_data = re_gen_passthrough[self.game]

            # Set options based on slot data
            start_room = ""
            for key, value in slot_data.items():
                opt = getattr(self.options, key, None)
                if opt is not None:
                    setattr(self.options, key, opt.from_any(value))
                elif key == "starting_room":
                    start_room = value

            self.start_is_default = start_room == ""
            self.starting_room = get_default_start(self.options.starting_scug) \
                if start_room == "" else start_room.upper()

    def create_regions(self):
        # Create and resolve regions and entrances
        genned_regions : dict[str, Region] = {}
        genned_connections = set()
        for data in regions.generate(self.options):
            # Get Region objects from all possible regions
            if isinstance(data, RegionData):
                genned_regions[data.name] = data.make(self, self.options)
            # Get all possible connections
            if isinstance(data, ConnectionData) or isinstance(data, GateData):
                genned_connections.add(data)

        # Connect all regions together. Rule Builder prunes impossible connections for us
        entrance_name_to_gate = {}
        for data in genned_connections:
            data.make(self, self.options, genned_regions)
            # If the Sparse Gates option is enabled, keep a dict mapping entrance names to item names
            if self.options.sparse_gates:
                if isinstance(data, GateData):
                    entrance_name_to_gate.update({n: data.item_name for n in data.entrance_names})
                elif isinstance(data, PortalConnection):
                    entrance_name_to_gate[data.entrance_name] = data.key_name

        # Assign starting region
        start = genned_regions[room_to_region[self.starting_room]]
        self.create_entrance(genned_regions["Menu"], start, None, "Starting Region")

        # Walk from start through each connection to find all the regions that should be populated
        new_regions = { genned_regions["Menu"], start }
        connected_regions = { genned_regions["Menu"], start }
        while any(new_regions):
            self.multiworld.regions.extend(new_regions)
            new_connections = {e for r in new_regions for e in r.exits
                               if e.connected_region not in connected_regions}
            new_regions = {e.connected_region for e in new_connections}
            # If the Sparse Gates option is enabled, choose only one of the gate connections to keep for each region.
            if self.options.sparse_gates:
                for r in new_regions:
                    con = [g for g in new_connections
                           if g.connected_region == r]
                    if not any([c for c in con if (c.name not in entrance_name_to_gate)]):
                        self.selected_sparse_gates.add(
                            entrance_name_to_gate[self.random.choice(con).name])
            connected_regions.update(new_regions)

        # Create locations
        locs = [data for data in locations.generate(self.options)
                if data.pre_generate(self.player, self.multiworld, self.options)]
        # Need to remember which food quest locs were generated for accessibility flag
        foodquest_locs = [(data, data.pre_generate(self.player, self.multiworld, self.options))
                          for data in locations.generate_foodquest(self.options)]

        # Resolve location rules
        genned_locs = locs + [l for l, v in foodquest_locs if v]
        for loc in genned_locs: loc.make(self, self.options)

        self.location_count = len(genned_locs)
        self.foodquest_accessibility_flag = sum(e << i for i, (_, e) in enumerate(foodquest_locs))

        # Create and resolve events
        for data in get_events(self.options, self.multiworld.get_regions(self.player)):
            data.make(self, self.options)

    def generate_basic(self) -> None:
        #################################################################
        # PRIORITY PASSAGES
        if (num := self.options.passage_priority.value) > 0:
            unprioritized_passage_locations = [
                l for l in self.multiworld.get_locations(self.player)
                if l.name.startswith("Passage - ") and l.progress_type == LocationProgressType.DEFAULT
            ]
            for loc in self.random.sample(unprioritized_passage_locations,
                                          min([num, len(unprioritized_passage_locations)])):
                loc.progress_type = LocationProgressType.PRIORITY

    def connect_starting_region(self, room: str):
        if not self.start_is_connected:
            if room == "":
                room = get_default_start(self.options.starting_scug)
            start = self.multiworld.get_region(room_to_region[room], self.player)
            self.multiworld.get_region('Menu', self.player).connect(start, "Starting region")
            self.start_is_connected = True

    def create_item(self, name: str) -> RainWorldItem:
        return items.all_items[name].generate_item(self.player)

    def create_items(self) -> None:
        added_items = 0

        if self.options.starting_scug != "Watcher":
            pool = {
                "Karma": 8 + self.options.extra_karma_cap_increases.value,
                **{gate.names[0]: 1 for gate in (
                    [g for g in gates if g.is_accessible(self.options)
                     and (not self.options.sparse_gates or g.item_name in self.selected_sparse_gates)]
                    if self.options.which_gate_behavior != "karma_only" else []
                )},
                **{f"Passage Token - {passage_proper_names[p]}": 1
                   for p in ([] if not self.options.randomize_passage_tokens
                             else passages_all if self.options.msc_enabled else passages_vanilla)},
                "The Mark": 1 if self.options.starting_scug != "Saint" else 0,
                "The Glow": 1,
                "Slag Key": 1 if self.options.starting_scug == "Red" else 0,
                "Citizen ID Drone": 1 if self.options.metropolis_should_populate else 0,
                "Scavenger Karma": 5 if self.options.starting_scug == "Artificer"
                                        and self.options.artificer_scavenger_karma else 0,
                "Longer Cycles": 1 if self.options.starting_scug == "Rivulet" else 0,
                "Disable Five Pebbles": 1 if self.options.starting_scug == "Rivulet" else 0,
                "Rarefaction Cell": 1 if self.options.starting_scug == "Rivulet" else 0,
                "Moon's Final Message": 1 if self.options.starting_scug == "Spear" else 0,
                "Spearmaster's Pearl": 1 if self.options.starting_scug == "Spear" else 0,
            }
        else:
            pool = {
                "Ripple": 12 + self.options.extra_karma_cap_increases.value,
                **{k: 1 for k, v in portal_keys.items() if (not v.spinning_top or self.options.spinning_top_keys)
                   and ("Daemon" not in v.name or self.options.daemon_keys)
                   and (not self.options.sparse_gates or v.name in self.selected_sparse_gates)},
                "Progressive Weaver": 4 if self.options.weaver_randomized else 0,
                "Dial Warp Ability": 1,
                "The Mark": 1,
            }
            if self.options.randomize_passage_tokens:
                pool.update({f"Passage Token - {passage_proper_names[p]}": 1
                             for p in (passages_all if self.options.msc_enabled else passages_vanilla)})

        if self.options.damage_upgrades > 0:
            pool["Spear Damage Increase"] = self.options.damage_upgrades.value
        if self.options.msc_enabled:
            pool.update(**{perk : 1 for perk in self.options.expedition_perks})

        precollect = { }

        if self.options.starting_region_code == "MS":
            precollect.update({"Bubble Weed": 1})

        for name, count in pool.items():
            for i in range(count):
                self.multiworld.itempool.append(self.create_item(name))
            added_items += count

        for name, count in precollect.items():
            for i in range(count):
                self.multiworld.push_precollected(self.create_item(name))

        #################################################################
        # FILLER POPULATION
        remaining_slots = self.location_count - added_items
        trap_fraction = self.options.pct_traps / 100

        if remaining_slots < 0:
            raise OptionError(f"Invalid YAML for {self.player_name}: "
                              f"Not enough location settings enabled to match the number of required items.")

        nontrap_weights = normalize(self.jitter(self.options.get_nontrap_weight_dict()))
        trap_weights = normalize(self.jitter(self.options.get_trap_weight_dict()))

        d: dict[str, float] = {}
        d.update({k: v * (1 - trap_fraction) for k, v in nontrap_weights.items()})
        d.update({k: v * trap_fraction for k, v in trap_weights.items()})

        self.multiworld.itempool += [self.create_item(e) for e in flounder2(d, remaining_slots)]

    def jitter(self, d: dict[Any, float]) -> dict[Any, float]:
        return {k: 0 if v == 0 else (v + self.random.random() * self.options.weight_jitter) for k, v in d.items()}

    def get_filler_item_name(self) -> str:
        # Get a single random filler item, weighted by options
        weights = normalize(self.jitter(self.options.get_nontrap_weight_dict()))
        r = self.random.random()
        count = 0.0
        for k, v in weights.items():
            count += v
            if r <= count:
                return k

        return "Rock"

    def set_rules(self) -> None:
        self.set_completion_rule(Has("Victory"))

    def fill_slot_data(self) -> Mapping[str, Any]:
        d = self.options.as_dict(
            # Plugin needs to know...
            "is_msc_enabled",  # ...whether MSC should be enabled.
            "is_watcher_enabled",  # ...whether The Watcher should be enabled.
            "which_campaign",  # ...which campaign should be selected.
            "passage_progress_without_survivor",  # ...if this setting doesn't match Remix.
            "death_link",  # ...whether to listen for death link notifications.
            "checks_passages",  # ...whether passages are randomized.
            "checks_foodquest",  # ...whether the food quest should be available.
            "checks_broadcasts",  # ...whether broadcasts should be available.
            "checks_tokens_pearls",  # ...whether all tokens should be available.
            "checks_shelters",  # ...whether shelters are checks.
            "checks_flowers",  # ...whether karma flowers are checks.
            "checks_devtokens",  # ...whether dev tokens should be checks.
            "which_victory_condition",  # ...which victory condition is a win.
            "which_gate_behavior",  # ...how gates should behave.
            "difficulty_echo_low_karma",  # ...how low-karma echo appearances should be handled.
            "rotted_region_target",  # ...how many regions must be rotted for Watcher's alt ending.
            "spinning_top_keys",  # ...whether Spinning Top warps need keys to open.
            "checks_spread_rot",  # ...whether spreading rot should be checks.
            "checks_weaver_encounters",  # ...whether encountering the Weaver should be checks.
            "randomize_weaver",  # ...whether the Weaver ability is randomized.
            "randomize_passage_tokens",  #...whether passage tokens are included in the item pool.
            "artificer_scavenger_karma",  #...whether Artificer's scavenger karma is randomized.

            # External tracker needs to know...
            "difficulty_glow", "difficulty_monk", "difficulty_hunter", "difficulty_outlaw", "difficulty_chieftain",
            "difficulty_nomad", "difficulty_extreme_threats", "checks_submerged", "difficulty_submerged",
            "checks_metropolis", "checks_foodquest_expanded", "logic_rotted_generation", "logic_ripplespace_min_req",
            "expedition_perks", "daemon_keys", "sparse_gates",
        )
        # ...which room to spawn in.  Empty string for default.
        d["starting_room"] = ("" if self.start_is_default
                              else ingame_capitalization.get(self.starting_room, self.starting_room))
        # ...which food quest checks are accessible.
        d["checks_foodquest_accessibility"] = (
            self.foodquest_accessibility_flag if self.options.checks_foodquest_expanded else 0)
        # ...the actual status of these regions.
        d["submerged_populated"] = int(self.options.submerged_should_populate)
        d["metropolis_populated"] = int(self.options.metropolis_should_populate)

        # ...which gates were generated if sparse gates is enabled.
        d["selected_sparse_gates"] = [self.item_name_to_id[g] for g in self.selected_sparse_gates
                                      if g in self.item_name_to_id.keys()]

        d["which_campaign"] = self.options.starting_scug
        d["apworld_version"] = self.world_version.as_simple_string()

        # Backwards compatibility
        d["checks_flowersanity"] = d["checks_flowers"]
        d["checks_sheltersanity"] = d["checks_shelters"]

        return d

    def generate_output(self, output_directory: str) -> None:
        if self.options.debug_output:
            import json
            from Utils import visualize_regions
            with open(f'{output_directory}/client_map.json', 'w') as f:
                json.dump({"locations": locations.classes.location_client_map, "items": items.item_client_names}, f)
            with open(f'{output_directory}/player_{self.player}_debug.json', 'w') as f:
                json.dump(fp=f, indent=2, obj={
                    "slot_data": self.fill_slot_data()
                })
            visualize_regions(self.multiworld.get_region("Menu", self.player), "rain_world.puml", show_locations=False)

    def write_spoiler_header(self, spoiler_handle: TextIO) -> None:
        if not self.start_is_default:
            spoiler_handle.write(f"Starting Region: {self.options.starting_region_name}\n")

    @staticmethod
    def interpret_slot_data(slot_data: dict[str, Any]) -> dict[str, Any]:
        """Universal Tracker support - synchronize UT internal multiworld with actual slot data."""
        return slot_data
