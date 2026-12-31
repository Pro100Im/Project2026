using Code.Game.Features.Town;
using System.Collections.Generic;

namespace Code.Game.Features.Research
{
    // Levels of the town research nodes. nodes: entities with ResearchId, ResearchLevel, ResearchMaxLevel and ResearchCost.
    public static class ResearchLevelQuery
    {
        public static bool IsMaxed(TownEntity node) => node.researchLevel.Value >= node.researchMaxLevel.Value;

        /// <summary>Price of the next level; a maxed node keeps the price of its last one.</summary>
        public static int NextCost(TownEntity node)
        {
            var next = NextIndex(node);
            return next < 0 ? node.researchCost.Value : node.researchNextLevels.Value[next].Cost;
        }

        /// <summary>
        /// The way on opens when the parent has all its levels. A node already started stays open:
        /// saves made before the tree was rebuilt may have it without its parent.
        /// </summary>
        public static bool ParentReady(TownEntity node, List<TownEntity> nodes)
        {
            if (!node.hasResearchParent || node.researchLevel.Value > 0)
                return true;

            var parent = Find(nodes, node.researchParent.Value);
            return parent != null && IsMaxed(parent);
        }

        /// <summary>True when the town has the building that the next level needs. buildings: entities with type and level.</summary>
        public static bool BuildingReady(TownEntity node, List<TownEntity> buildings)
        {
            var next = NextIndex(node);

            if (next >= 0)
            {
                var level = node.researchNextLevels.Value[next];
                return !level.HasBuildingRequirement || HasBuilding(level.RequiredBuilding, level.RequiredBuildingLevel, buildings);
            }

            if (!node.hasResearchRequiredBuilding)
                return true;

            var requiredLevel = node.hasResearchRequiredBuildingLevel
                ? node.researchRequiredBuildingLevel.Value
                : 1;

            return HasBuilding(node.researchRequiredBuilding.Value, requiredLevel, buildings);
        }

        public static TownEntity Find(List<TownEntity> nodes, ResearchId id)
        {
            for (var i = 0; i < nodes.Count; i++)
            {
                if (nodes[i].researchId.Value == id)
                    return nodes[i];
            }

            return null;
        }

        // Index in ResearchNextLevels, -1 for the first level.
        private static int NextIndex(TownEntity node)
        {
            if (!node.hasResearchNextLevels)
                return -1;

            var last = node.researchNextLevels.Value.Length - 1;
            var next = node.researchLevel.Value - 1;
            return next < last ? next : last;
        }

        private static bool HasBuilding(BuildingType type, int requiredLevel, List<TownEntity> buildings)
        {
            for (var i = 0; i < buildings.Count; i++)
            {
                var building = buildings[i];

                if (building.townBuildingType.Value == type)
                    return building.townBuildingLevel.Value >= requiredLevel;
            }

            return false;
        }
    }
}
