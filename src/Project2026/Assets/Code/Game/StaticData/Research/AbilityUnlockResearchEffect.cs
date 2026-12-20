using System;

namespace Code.Game.StaticData.Research
{
    // The ability can be equipped and cast once the node is owned.
    [Serializable]
    public class AbilityUnlockResearchEffect : ResearchEffect
    {
        public AbilityKind Kind;

        public override void ApplyTown(TownEntity node) => node.AddResearchAbilityUnlock(Kind);

        public override void ApplyGame(GameEntity node) => node.AddResearchAbilityUnlock(Kind);
    }
}
