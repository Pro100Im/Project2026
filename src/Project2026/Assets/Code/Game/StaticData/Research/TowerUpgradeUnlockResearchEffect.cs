using Code.Game.StaticData.Configs;
using System;

namespace Code.Game.StaticData.Research
{
    /// <summary>Owned node: towers may take the <see cref="Upgrade"/> config in battle.</summary>
    [Serializable]
    public class TowerUpgradeUnlockResearchEffect : ResearchEffect
    {
        public EntityConfig Upgrade;

        public override void ApplyTown(TownEntity node) => node.AddResearchTowerUpgradeUnlock(Upgrade);

        public override void ApplyGame(GameEntity node) => node.AddResearchTowerUpgradeUnlock(Upgrade);
    }
}
