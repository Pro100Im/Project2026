using Code.Game.StaticData.Configs;
using System;

namespace Code.Game.StaticData.Research
{
    /// <summary>Owned node: every spawned unit of <see cref="Kind"/> also gets the properties of <see cref="Upgrade"/>.</summary>
    [Serializable]
    public class UnitUpgradeResearchEffect : ResearchEffect
    {
        public UnitKind Kind;
        public EntityConfig Upgrade;

        public override void ApplyTown(TownEntity node) => node.AddResearchUnitUpgrade(Kind, Upgrade);

        public override void ApplyGame(GameEntity node) => node.AddResearchUnitUpgrade(Kind, Upgrade);
    }
}
