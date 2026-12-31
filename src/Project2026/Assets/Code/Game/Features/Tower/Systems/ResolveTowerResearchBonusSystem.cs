using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Tower.Systems
{
    // Sums the owned stat researches of each tower kind onto the TowerOption entity of that kind.
    public class ResolveTowerResearchBonusSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _options;
        private readonly IGroup<GameEntity> _nodes;
        private readonly List<GameEntity> _optionsBuffer = new(8);
        private readonly List<GameEntity> _nodesBuffer = new(16);

        public ResolveTowerResearchBonusSystem()
        {
            var game = Contexts.sharedInstance.game;
            _options = TowerPrice.Options(game);
            _nodes = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.ResearchNode,
                    GameMatcher.ResearchLevel,
                    GameMatcher.ResearchTowerStat));
        }

        public void Execute()
        {
            var options = _options.GetEntities(_optionsBuffer);
            var nodes = _nodes.GetEntities(_nodesBuffer);

            for (var i = 0; i < options.Count; i++)
            {
                var option = options[i];
                var kind = option.towerKind.Value;
                var damage = 0f;
                var speed = 0f;
                var range = 0f;
                var discount = 0f;
                var burnDamage = 0f;
                var burnDuration = 0f;
                var areaRadius = 0f;
                var stunChance = 0f;

                for (var j = 0; j < nodes.Count; j++)
                {
                    var node = nodes[j];
                    var stat = node.researchTowerStat;

                    var level = node.researchLevel.Value;

                    if (level <= 0 || stat.Kind != kind)
                        continue;

                    var value = stat.Value * level;

                    switch (stat.Stat)
                    {
                        case TowerStat.Damage: damage += value; break;
                        case TowerStat.AttackSpeed: speed += value; break;
                        case TowerStat.Range: range += value; break;
                        case TowerStat.Discount: discount += value; break;
                        case TowerStat.BurnDamage: burnDamage += value; break;
                        case TowerStat.BurnDuration: burnDuration += value; break;
                        case TowerStat.AreaRadius: areaRadius += value; break;
                        case TowerStat.StunChance: stunChance += value; break;
                    }
                }

                if (!option.hasTowerResearchBonus)
                {
                    option.AddTowerResearchBonus(damage, speed, range, discount, burnDamage, burnDuration, areaRadius, stunChance);
                    continue;
                }

                var current = option.towerResearchBonus;

                if (current.Damage != damage || current.AttackSpeed != speed || current.Range != range || current.Discount != discount
                    || current.BurnDamage != burnDamage || current.BurnDuration != burnDuration || current.AreaRadius != areaRadius
                    || current.StunChance != stunChance)
                    option.ReplaceTowerResearchBonus(damage, speed, range, discount, burnDamage, burnDuration, areaRadius, stunChance);
            }
        }
    }
}
