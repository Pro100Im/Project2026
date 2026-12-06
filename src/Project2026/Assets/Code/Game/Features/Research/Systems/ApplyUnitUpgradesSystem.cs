using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Research.Systems
{
    /// <summary>
    /// Applies the upgrade configs of owned research nodes to a unit once, on the frame it is spawned
    /// (after SpawnFeature, before the view is created).
    /// </summary>
    public class ApplyUnitUpgradesSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _units;
        private readonly IGroup<GameEntity> _nodes;
        private readonly List<GameEntity> _unitsBuffer = new(32);
        private readonly List<GameEntity> _nodesBuffer = new(32);

        public ApplyUnitUpgradesSystem()
        {
            var game = Contexts.sharedInstance.game;

            _units = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Unit,
                    GameMatcher.UnitKind)
                .NoneOf(
                    GameMatcher.UnitUpgradesApplied));

            _nodes = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.ResearchNode,
                    GameMatcher.ResearchLevel,
                    GameMatcher.ResearchUnitUpgrade));
        }

        public void Execute()
        {
            if (_units.count == 0)
                return;

            var units = _units.GetEntities(_unitsBuffer);
            var nodes = _nodes.GetEntities(_nodesBuffer);

            for (var i = 0; i < units.Count; i++)
            {
                var unit = units[i];
                var kind = unit.unitKind.Value;

                for (var j = 0; j < nodes.Count; j++)
                {
                    var node = nodes[j];
                    var upgrade = node.researchUnitUpgrade;

                    if (node.researchLevel.Value <= 0 || upgrade.Kind != kind || upgrade.Config == null)
                        continue;

                    var properties = upgrade.Config.Properties;

                    for (var k = 0; k < properties.Length; k++)
                        properties[k].Apply(unit);
                }

                unit.isUnitUpgradesApplied = true;
            }
        }
    }
}
