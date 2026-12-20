using Code.Game.Common.Entity;
using Code.Game.Features.Tower;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Damage.Systems
{
    // Scales the damage a tower deals by the research damage bonus of its kind; runs after the damage is summed up.
    public class TowerDamageBonusSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _damages;
        private readonly IGroup<GameEntity> _options;
        private readonly List<GameEntity> _buffer = new(32);
        private readonly List<GameEntity> _optionsBuffer = new(4);

        public TowerDamageBonusSystem()
        {
            var game = Contexts.sharedInstance.game;
            _damages = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TotalDamage,
                    GameMatcher.OwnerId,
                    GameMatcher.DamageRequest));
            _options = TowerPrice.Options(game);
        }

        public void Execute()
        {
            if (_damages.count == 0)
                return;

            var options = _options.GetEntities(_optionsBuffer);
            var damages = _damages.GetEntities(_buffer);

            for (var i = 0; i < damages.Count; i++)
            {
                var damage = damages[i];
                var total = damage.totalDamage.Value;

                if (total <= 0)
                    continue;

                var attacker = GetGameEntityById.Get(damage.ownerId.Value);

                if (attacker == null || !attacker.isTower)
                    continue;

                var option = TowerPrice.FindOption(attacker, options);

                if (option == null || !option.hasTowerResearchBonus || option.towerResearchBonus.Damage <= 0f)
                    continue;

                damage.ReplaceTotalDamage(Mathf.RoundToInt(total * (1f + option.towerResearchBonus.Damage)));
            }
        }
    }
}
