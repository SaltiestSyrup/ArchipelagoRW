from rule_builder.options import OptionFilter
from rule_builder.rules import Has, True_, False_, Filtered, Rule
from worlds.rain_world.options import WhichCampaign, DifficultyGlow, ChecksSubmerged, ExpeditionPerks, \
    DifficultyPlatforming


def perk_in_pool(perk: str) -> OptionFilter:
    return OptionFilter(ExpeditionPerks, perk, operator="contains")


def has_perk(perk: str) -> Rule:
    return Has(perk, options=[perk_in_pool(perk)])

easy = Filtered(True_(), options=[OptionFilter(DifficultyPlatforming, DifficultyPlatforming.option_easy)])
medium = Filtered(True_(), options=[OptionFilter(DifficultyPlatforming, DifficultyPlatforming.option_medium)])
hard = Filtered(True_(), options=[OptionFilter(DifficultyPlatforming, DifficultyPlatforming.option_hard)])

survivor = Filtered(True_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_survivor)])
monk = Filtered(True_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_monk)])
hunter = Filtered(True_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_hunter)])
gourmand = Filtered(True_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_gourmand)])
artificer = Filtered(True_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_artificer)])
rivulet = Filtered(True_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_rivulet)])
spearmaster = Filtered(True_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_spearmaster)])
saint = Filtered(True_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_saint)])
watcher = Filtered(True_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_watcher)])

not_survivor = Filtered(False_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_survivor)], filtered_resolution=True)
not_monk = Filtered(False_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_monk)], filtered_resolution=True)
not_hunter = Filtered(False_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_hunter)], filtered_resolution=True)
not_gourmand = Filtered(False_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_gourmand)], filtered_resolution=True)
not_artificer = Filtered(False_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_artificer)], filtered_resolution=True)
not_rivulet = Filtered(False_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_rivulet)], filtered_resolution=True)
not_spearmaster = Filtered(False_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_spearmaster)], filtered_resolution=True)
not_saint = Filtered(False_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_saint)], filtered_resolution=True)
not_watcher = Filtered(False_(), options=[OptionFilter(WhichCampaign, WhichCampaign.option_watcher)], filtered_resolution=True)

can_explosive_jump = has_perk("Explosive Jump Perk") | artificer
is_agile = has_perk("Agility Perk") | rivulet
is_aquatic = Has("Aquatic Perk") | rivulet | (Has("Karma", 10) & saint)
glow_logic = [OptionFilter(DifficultyGlow, DifficultyGlow.option_true)]
submerged_should_populate = ((OptionFilter(ChecksSubmerged, 2))
                             | ((False_()
                                 | OptionFilter(WhichCampaign, WhichCampaign.option_rivulet)
                                 | perk_in_pool("Aquatic Perk"))
                                & OptionFilter(ChecksSubmerged, 1)))