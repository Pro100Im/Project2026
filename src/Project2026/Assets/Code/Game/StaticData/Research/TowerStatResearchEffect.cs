using System;

namespace Code.Game.StaticData.Research
{
    /// <summary>Owned node: towers of <see cref="Kind"/> get <see cref="Value"/> (a fraction) more of <see cref="Stat"/>.</summary>
    [Serializable]
    public class TowerStatResearchEffect : ResearchEffect
    {
        public TowerKind Kind;
        public TowerStat Stat;
        public float Value;

        public override void ApplyTown(TownEntity node) => node.AddResearchTowerStat(Kind, Stat, Value);

        public override void ApplyGame(GameEntity node) => node.AddResearchTowerStat(Kind, Stat, Value);
    }
}
