using Code.Game.StaticData.Configs;
using Code.Infrastructure.Persistence;
using System.Collections.Generic;

namespace Code.Game.Features.Research
{
    public static class TowerUpgradeUnlockQuery
    {
        // nodes: Game research nodes with ResearchLevel and ResearchTowerUpgradeUnlock.
        public static bool IsUnlocked(EntityConfig upgrade, List<GameEntity> nodes, IUserProgressService progress)
        {
            if (upgrade == null)
                return false;

            for (var i = 0; i < nodes.Count; i++)
            {
                var node = nodes[i];

                if (node.researchLevel.Value <= 0 || node.researchTowerUpgradeUnlock.Value != upgrade)
                    continue;

                if (ResearchBuildingQuery.IsReady(node, progress))
                    return true;
            }

            return false;
        }
    }
}
