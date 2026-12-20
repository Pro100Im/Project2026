using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Tower.Systems
{
    // Puts the research attack speed and range bonuses of the tower's kind on top of the base values a build or an upgrade just set.
    public class ApplyTowerResearchStatsSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _towers;
        private readonly IGroup<GameEntity> _options;
        private readonly List<GameEntity> _buffer = new(8);
        private readonly List<GameEntity> _optionsBuffer = new(4);

        public ApplyTowerResearchStatsSystem()
        {
            var game = Contexts.sharedInstance.game;
            _towers = game.GetGroup(GameMatcher.TowerStatsPending);
            _options = TowerPrice.Options(game);
        }

        public void Execute()
        {
            if (_towers.count == 0)
                return;

            var options = _options.GetEntities(_optionsBuffer);
            var towers = _towers.GetEntities(_buffer);

            for (var i = 0; i < towers.Count; i++)
            {
                var tower = towers[i];
                tower.isTowerStatsPending = false;

                var option = TowerPrice.FindOption(tower, options);

                if (option == null || !option.hasTowerResearchBonus)
                    continue;

                var speed = option.towerResearchBonus.AttackSpeed;
                var range = option.towerResearchBonus.Range;

                if (speed > 0f && tower.hasAttackCooldown)
                    tower.ReplaceAttackCooldown(tower.attackCooldown.Value / (1f + speed));

                if (range <= 0f)
                    continue;

                if (tower.hasRange)
                    tower.ReplaceRange(tower.range.Value * (1f + range));

                if (tower.hasDetectionRange)
                    tower.ReplaceDetectionRange(tower.detectionRange.Value * (1f + range));
            }
        }
    }
}
