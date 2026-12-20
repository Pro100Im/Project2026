using System.Collections.Generic;

namespace Code.Game.Features.Research
{
    // nodes: the research nodes that carry ResearchAbilityUnlock and ResearchLevel.
    public static class AbilityUnlockQuery
    {
        public static bool IsReady(AbilityKind kind, List<GameEntity> nodes)
        {
            for (var i = 0; i < nodes.Count; i++)
            {
                if (nodes[i].researchLevel.Value > 0 && nodes[i].researchAbilityUnlock.Value == kind)
                    return true;
            }

            return false;
        }

        public static bool IsReady(AbilityKind kind, List<TownEntity> nodes)
        {
            for (var i = 0; i < nodes.Count; i++)
            {
                if (nodes[i].researchLevel.Value > 0 && nodes[i].researchAbilityUnlock.Value == kind)
                    return true;
            }

            return false;
        }
    }
}
