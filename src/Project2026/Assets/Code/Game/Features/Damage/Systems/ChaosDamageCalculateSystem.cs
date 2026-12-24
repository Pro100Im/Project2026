using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Damage.Systems
{
    // Chaos damage ignores resistances: they are taken off every hit, and a beam deals many small ones.
    public class ChaosDamageCalculateSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _damages;
        private readonly List<GameEntity> _damagesBuffer = new(86);

        public ChaosDamageCalculateSystem()
        {
            _damages = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TotalDamage,
                    GameMatcher.OwnerId,
                    GameMatcher.TargetId,
                    GameMatcher.DamageRequest));
        }

        public void Execute()
        {
            var damages = _damages.GetEntities(_damagesBuffer);

            for (var i = 0; i < damages.Count; i++)
            {
                var damage = damages[i];
                var attacker = GetGameEntityById.Get(damage.ownerId.Value);

                if (attacker == null || !attacker.hasChaosDamage)
                    continue;

                var scale = damage.hasDamageScale ? damage.damageScale.Value : 1f;
                var dealt = Mathf.Max(1, Mathf.RoundToInt(attacker.chaosDamage.Value * scale));

                damage.ReplaceTotalDamage(damage.totalDamage.Value + dealt);
            }
        }
    }
}
