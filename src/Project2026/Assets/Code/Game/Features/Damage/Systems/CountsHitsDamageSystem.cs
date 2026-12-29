using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Damage.Systems
{
    /// <summary>A target that counts hits loses one point per hit, whatever the damage worked out to.</summary>
    public class CountsHitsDamageSystem : IExecuteSystem
    {
        private const int HitDamage = 1;

        private readonly IGroup<GameEntity> _damages;

        private readonly List<GameEntity> _damagesBuffer = new(86);

        public CountsHitsDamageSystem()
        {
            _damages = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TotalDamage,
                    GameMatcher.TargetId,
                    GameMatcher.DamageRequest));
        }

        public void Execute()
        {
            var damages = _damages.GetEntities(_damagesBuffer);

            for (var i = 0; i < damages.Count; i++)
            {
                var target = GetGameEntityById.Get(damages[i].targetId.Value);

                if (target != null && target.isCountsHits)
                    damages[i].ReplaceTotalDamage(HitDamage);
            }
        }
    }
}
