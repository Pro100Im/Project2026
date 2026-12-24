using Code.Game.Common.Entity;
using Code.Game.Features.Tower;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Damage.Systems
{
    // Scales the damage a tower deals by the research damage bonus of its kind, and the ticks of the burns it set
    // by the burn damage bonus; runs after the damage is summed up.
    public class TowerDamageBonusSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _damages;
        private readonly IGroup<GameEntity> _options;
        private readonly List<GameEntity> _buffer = new(32);
        private readonly List<GameEntity> _optionsBuffer = new(8);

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

                if (attacker == null)
                    continue;

                // A burn deals its ticks itself; the tower that set it is the burn's owner.
                var burn = attacker.hasCombustionCoolDown && attacker.hasOwnerId;
                var tower = burn ? GetGameEntityById.Get(attacker.ownerId.Value) : attacker;

                if (tower == null || !tower.isTower)
                    continue;

                var bonus = TowerPrice.Bonus(tower, options);
                var value = bonus == null ? 0f : burn ? bonus.BurnDamage : bonus.Damage;

                if (value <= 0f)
                    continue;

                damage.ReplaceTotalDamage(Mathf.RoundToInt(total * (1f + value)));
            }
        }
    }
}
