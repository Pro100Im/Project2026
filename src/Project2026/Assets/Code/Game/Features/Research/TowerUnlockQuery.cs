using Code.Infrastructure.Persistence;
using System.Collections.Generic;

namespace Code.Game.Features.Research
{
    public static class TowerUnlockQuery
    {
        public static bool IsReady(TowerKind kind, List<GameEntity> nodes, IUserProgressService progress)
        {
            for (var i = 0; i < nodes.Count; i++)
            {
                var node = nodes[i];

                if (node.researchLevel.Value <= 0 || node.researchTowerUnlock.Value != kind)
                    continue;

                if (BuildingReady(node, progress))
                    return true;
            }

            return false;
        }

        private static bool BuildingReady(GameEntity node, IUserProgressService progress)
        {
            if (!node.hasResearchRequiredBuilding)
                return true;

            var requiredLevel = node.hasResearchRequiredBuildingLevel
                ? node.researchRequiredBuildingLevel.Value
                : 1;

            return progress.TryGetBuildingLevel(node.researchRequiredBuilding.Value, out var level)
                && level >= requiredLevel;
        }
    }
}
