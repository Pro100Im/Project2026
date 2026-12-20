using Code.Infrastructure.Persistence;

namespace Code.Game.Features.Research
{
    public static class ResearchBuildingQuery
    {
        // True when the node needs no building or the saved town has it at the required level.
        public static bool IsReady(GameEntity node, IUserProgressService progress)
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
