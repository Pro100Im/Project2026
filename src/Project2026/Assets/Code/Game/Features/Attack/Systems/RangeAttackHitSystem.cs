using Code.Game.Features.Audio;
using Code.Game.Common.Entity;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Attack.Systems
{
    public class RangeAttackHitSystem : IExecuteSystem
    {
        private readonly IGroup<GameEntity> _attacks;
        private readonly List<GameEntity> _attacksBuffer = new(86);

        public RangeAttackHitSystem()
        {
            _attacks = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Id,
                    GameMatcher.OwnerId,
                    GameMatcher.TargetId,
                    GameMatcher.TrajectoryPathProgress));
        }

        public void Execute()
        {
            var attacks = _attacks.GetEntities(_attacksBuffer);

            for (var i = 0; i < attacks.Count; i++)
            {
                var attack = attacks[i];

                if (attack.hasAreaAttack || attack.trajectoryPathProgress.Value < 1)
                    continue;

                var target = GetGameEntityById.Get(attack.targetId.Value);

                if (target != null && !target.isDead)
                {
                    var damage = CreateGameEntity.Empty();

                    damage.AddOwnerId(attack.ownerId.Value);
                    damage.AddTargetId(attack.targetId.Value);
                    damage.AddTargetPoint(attack.targetPoint.Value);
                    damage.AddTotalDamage(0);
                    damage.isDamageRequest = true;
                    damage.isDamageEffectRequest = true;

                    AudioRequests.Play(SoundId.Hit);

                    // to do check
                    var damageEffect = CreateGameEntity.Empty();

                    damageEffect.AddOwnerId(attack.id.Value);
                    damageEffect.AddTargetId(attack.targetId.Value);
                    damageEffect.AddTargetPoint(attack.targetPoint.Value);
                    damageEffect.isEffectCheckRequest = true;
                }

                attack.isDestructed = true;
            }
        }
    }
}