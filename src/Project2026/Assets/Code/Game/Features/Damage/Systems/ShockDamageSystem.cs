using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Damage.Systems
{
    /// <summary>
    /// A shocked unit takes more damage from everything; runs after the damage is summed up. Damage is whole, so what is
    /// left of the bonus is carried over to the next hit: small ticks of a burn or a beam get their share too.
    /// </summary>
    public class ShockDamageSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _damages;
        private readonly List<GameEntity> _buffer = new(86);

        public ShockDamageSystem()
        {
            _damages = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TotalDamage,
                    GameMatcher.TargetId,
                    GameMatcher.DamageRequest));
        }

        public void Execute()
        {
            if (_damages.count == 0)
                return;

            var damages = _damages.GetEntities(_buffer);

            for (var i = 0; i < damages.Count; i++)
            {
                var total = damages[i].totalDamage.Value;

                if (total <= 0)
                    continue;

                var target = GetGameEntityById.Get(damages[i].targetId.Value);

                if (target == null || !target.hasShockDebuff)
                    continue;

                var shock = target.shockDebuff;
                var bonus = (total * shock.Power) + shock.Carry;
                var whole = Mathf.FloorToInt(bonus + 0.001f);

                target.ReplaceShockDebuff(shock.Power, Mathf.Max(0f, bonus - whole));

                if (whole > 0)
                    damages[i].ReplaceTotalDamage(total + whole);
            }
        }
    }
}
