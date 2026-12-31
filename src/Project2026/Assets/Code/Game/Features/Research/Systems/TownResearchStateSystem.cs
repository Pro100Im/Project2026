using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Research.Systems
{
    public class TownResearchStateSystem : IExecuteSystem
    {
        private readonly IGroup<TownEntity> _nodes;
        private readonly IGroup<TownEntity> _exchequer;
        private readonly IGroup<TownEntity> _buildings;

        private readonly List<TownEntity> _nodesBuffer = new(32);
        private readonly List<TownEntity> _buildingsBuffer = new(16);

        public TownResearchStateSystem()
        {
            var town = Contexts.sharedInstance.town;

            _nodes = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.ResearchNode,
                    TownMatcher.ResearchId,
                    TownMatcher.ResearchLevel,
                    TownMatcher.ResearchMaxLevel,
                    TownMatcher.ResearchCost));

            _exchequer = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownResources,
                    TownMatcher.TownKnowledge));

            _buildings = town.GetGroup(TownMatcher
                .AllOf(
                    TownMatcher.TownBuilding,
                    TownMatcher.TownBuildingType,
                    TownMatcher.TownBuildingLevel));
        }

        public void Execute()
        {
            var exchequer = _exchequer.GetSingleEntity();

            if (exchequer == null)
                return;

            var knowledge = exchequer.townKnowledge.Value;
            var nodes = _nodes.GetEntities(_nodesBuffer);
            var buildings = _buildings.GetEntities(_buildingsBuffer);

            for (var i = 0; i < nodes.Count; i++)
            {
                var node = nodes[i];
                var state = ResolveState(node, nodes, buildings, knowledge);

                if (node.hasResearchNodeState && node.researchNodeState.Value == state)
                    continue;

                if (node.hasResearchNodeState)
                    node.ReplaceResearchNodeState(state);
                else
                    node.AddResearchNodeState(state);
            }
        }

        private static ResearchNodeState ResolveState(TownEntity node, List<TownEntity> nodes, List<TownEntity> buildings, int knowledge)
        {
            if (ResearchLevelQuery.IsMaxed(node))
                return ResearchNodeState.Owned;

            if (!ResearchLevelQuery.ParentReady(node, nodes) || !ResearchLevelQuery.BuildingReady(node, buildings))
                return ResearchNodeState.Locked;

            return knowledge < ResearchLevelQuery.NextCost(node)
                ? ResearchNodeState.Unaffordable
                : ResearchNodeState.Available;
        }
    }
}
