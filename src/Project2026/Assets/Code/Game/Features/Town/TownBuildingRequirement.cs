using Code.Game.StaticData.Configs;
using System.Collections.Generic;

namespace Code.Game.Features.Town
{
    public static class TownBuildingRequirement
    {
        /// <summary>
        /// True when the level needs no other building or the town has it at the required level.
        /// Otherwise <paramref name="missing"/> is the title of the level to build first.
        /// </summary>
        public static bool IsMet(TownBuildingLevelData data, List<TownEntity> buildings, out string missing)
        {
            missing = null;

            var requiredLevel = data.RequiredBuildingLevel;

            if (requiredLevel <= 0)
                return true;

            for (var i = 0; i < buildings.Count; i++)
            {
                var building = buildings[i];

                if (building.townBuildingType.Value != data.RequiredBuilding)
                    continue;

                if (building.townBuildingLevel.Value >= requiredLevel)
                    return true;

                var config = building.townBuildingConfig.Value;
                missing = requiredLevel <= config.Levels.Length
                    ? config.Levels[requiredLevel - 1].Title
                    : config.Title;

                return false;
            }

            // The town has no such building at all.
            missing = string.Empty;
            return false;
        }
    }
}
