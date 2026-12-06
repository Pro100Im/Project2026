using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Heal.Systems
{
    /// <summary>Heal cast timeline: the heal lands when Duration runs out, the healer may cast again after Cooldown.</summary>
    public class HealCastEndSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _casts;
        private readonly List<GameEntity> _buffer = new(86);

        public HealCastEndSystem()
        {
            _casts = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.HealCast,
                    GameMatcher.OwnerId,
                    GameMatcher.HealTargetId,
                    GameMatcher.Cooldown,
                    GameMatcher.Duration));
        }

        public void Execute()
        {
            var casts = _casts.GetEntities(_buffer);

            for (var i = 0; i < casts.Count; i++)
            {
                var cast = casts[i];

                if (cast.isDestructed)
                    continue;

                var owner = GetGameEntityById.Get(cast.ownerId.Value);

                if (cast.isAttackHitPending)
                {
                    if (cast.duration.Value > 0)
                        continue;

                    if (owner != null && !owner.isDead && owner.hasHealAmount)
                    {
                        var request = CreateGameEntity.Empty();

                        request.AddOwnerId(cast.ownerId.Value);
                        request.AddHealTargetId(cast.healTargetId.Value);
                        request.AddHealAmount(owner.healAmount.Value);
                        request.isHealRequest = true;
                    }

                    cast.isAttackHitPending = false;
                }

                if (cast.cooldown.Value > 0)
                    continue;

                if (owner != null && owner.isHealer)
                    owner.isHealAvailable = true;

                cast.isDestructed = true;
            }
        }
    }
}
