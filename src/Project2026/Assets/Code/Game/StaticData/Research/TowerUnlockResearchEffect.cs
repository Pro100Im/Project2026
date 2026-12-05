using System;

namespace Code.Game.StaticData.Research
{
    [Serializable]
    public class TowerUnlockResearchEffect : ResearchEffect
    {
        public TowerKind Kind;

        public override void ApplyTown(TownEntity node) => node.AddResearchTowerUnlock(Kind);

        public override void ApplyGame(GameEntity node) => node.AddResearchTowerUnlock(Kind);
    }
}
