using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Effect.Systems
{
    /// <summary>
    /// Blinds the unit: it moves on but does not attack. A blinded unit and one that has just recovered are skipped,
    /// so several light towers cannot keep an enemy blind forever.
    /// </summary>
    public class ApplyBlindEffectSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _effectRequests;

        private readonly List<GameEntity> _effectRequestsBuffer = new(64);

        public ApplyBlindEffectSystem()
        {
            _effectRequests = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.OwnerId,
                    GameMatcher.TargetId,
                    GameMatcher.TargetPoint,
                    GameMatcher.EffectCheckRequest));
        }

        public void Execute()
        {
            var requests = _effectRequests.GetEntities(_effectRequestsBuffer);

            for (var i = 0; i < requests.Count; i++)
            {
                var request = requests[i];
                var source = GetGameEntityById.Get(request.ownerId.Value);
                var target = GetGameEntityById.Get(request.targetId.Value);

                if (source == null || target == null || !source.hasBlindEffect || target.isDead)
                    continue;

                request.isDestructed = true;

                if (target.isBlindDebuff || target.isBlindImmune)
                    continue;

                var effect = CreateGameEntity.Empty();

                effect.AddOwnerId(source.id.Value);
                effect.AddTargetId(target.id.Value);
                effect.AddSpawnPosition(request.targetPoint.Value);
                effect.isEffect = true;
                effect.isAttached = true;

                foreach (var property in source.blindEffect.Value.Properties)
                    property.Apply(effect);

                effect.AddDuration(effect.blindDuration.Value);
                target.isBlindDebuff = true;
            }
        }
    }
}
