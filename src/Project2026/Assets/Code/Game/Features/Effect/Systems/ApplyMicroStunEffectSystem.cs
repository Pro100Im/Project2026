using Code.Game.Common.Entity;
using Code.Game.Common.Random;
using Code.Game.Features.Tower;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Effect.Systems
{
    /// <summary>
    /// Every projectile of a tower with MicroStunEffect that hits may stun: the chance is the researched StunChance
    /// of the tower's kind. A stunned unit carries one stun, another one starts its time anew.
    /// </summary>
    public class ApplyMicroStunEffectSystem : IExecuteSystem
    {
        private readonly IRandomService _random;

        private readonly IGroup<GameEntity> _requests;
        private readonly IGroup<GameEntity> _stuns;
        private readonly IGroup<GameEntity> _options;

        private readonly List<GameEntity> _requestsBuffer = new(124);
        private readonly List<GameEntity> _stunsBuffer = new(124);
        private readonly List<GameEntity> _optionsBuffer = new(8);

        public ApplyMicroStunEffectSystem(IRandomService random)
        {
            _random = random;

            var game = Contexts.sharedInstance.game;

            _requests = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.OwnerId,
                    GameMatcher.TargetId,
                    GameMatcher.TargetPoint,
                    GameMatcher.EffectCheckRequest));

            _stuns = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.TargetId,
                    GameMatcher.Duration,
                    GameMatcher.MicroStunDuration,
                    GameMatcher.Effect));

            _options = TowerPrice.Options(game);
        }

        public void Execute()
        {
            if (_requests.count == 0)
                return;

            var options = _options.GetEntities(_optionsBuffer);
            var requests = _requests.GetEntities(_requestsBuffer);

            for (var i = 0; i < requests.Count; i++)
            {
                var request = requests[i];
                var projectile = GetGameEntityById.Get(request.ownerId.Value);
                var target = GetGameEntityById.Get(request.targetId.Value);

                if (projectile == null || !projectile.hasOwnerId || target == null || target.isDead)
                    continue;

                var tower = GetGameEntityById.Get(projectile.ownerId.Value);

                if (tower == null || !tower.isTower || !tower.hasMicroStunEffect)
                    continue;

                var bonus = TowerPrice.Bonus(tower, options);

                if (bonus == null || bonus.StunChance <= 0f || _random.GetGlobalRandom(0f, 1f) >= bonus.StunChance)
                    continue;

                var stun = target.isMicroStunDebuff ? ActiveStun(target.id.Value) : null;

                if (stun != null)
                    stun.ReplaceDuration(stun.microStunDuration.Value);
                else
                    Create(tower, target, request);
            }
        }

        private static void Create(GameEntity tower, GameEntity target, GameEntity request)
        {
            var effect = CreateGameEntity.Empty();

            effect.AddOwnerId(tower.id.Value);
            effect.AddTargetId(target.id.Value);
            effect.AddSpawnPosition(request.targetPoint.Value);
            effect.isEffect = true;
            effect.isAttached = true;

            foreach (var property in tower.microStunEffect.Value.Properties)
                property.Apply(effect);

            effect.AddDuration(effect.microStunDuration.Value);
            target.isMicroStunDebuff = true;
        }

        private GameEntity ActiveStun(int targetId)
        {
            // Read anew every time: a stun created for an earlier request of this frame must be found too.
            var stuns = _stuns.GetEntities(_stunsBuffer);

            for (var i = 0; i < stuns.Count; i++)
            {
                if (stuns[i].targetId.Value == targetId && !stuns[i].isDestructed)
                    return stuns[i];
            }

            return null;
        }
    }
}
