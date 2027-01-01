using Code.Game.Common.Entity;
using Code.Game.Common.Random;
using Code.Game.Features.Tower;
using Entitas;
using System.Collections.Generic;

namespace Code.Game.Features.Effect.Systems
{
    /// <summary>
    /// A hit may stun when the one who strikes has MicroStunEffect: a tower through its projectile, with the researched
    /// StunChance of its kind, or a unit with its own blow, with its MicroStunChance.
    /// A stunned unit carries one stun, another one starts its time anew.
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
                var attacker = GetGameEntityById.Get(request.ownerId.Value);
                var target = GetGameEntityById.Get(request.targetId.Value);

                if (attacker == null || target == null || target.isDead)
                    continue;

                var striker = Striker(attacker);

                if (striker == null || !striker.hasMicroStunEffect)
                    continue;

                var chance = Chance(striker, options);

                if (chance <= 0f || _random.GetGlobalRandom(0f, 1f) >= chance)
                    continue;

                var stun = target.isMicroStunDebuff ? ActiveStun(target.id.Value) : null;

                if (stun != null)
                    stun.ReplaceDuration(stun.microStunDuration.Value);
                else
                    Create(striker, target, request);
            }
        }

        // A unit strikes itself, a tower through its projectile.
        private static GameEntity Striker(GameEntity attacker)
        {
            if (attacker.isUnit)
                return attacker;

            var tower = attacker.hasOwnerId ? GetGameEntityById.Get(attacker.ownerId.Value) : null;

            return tower != null && tower.isTower ? tower : null;
        }

        private static float Chance(GameEntity striker, List<GameEntity> options)
        {
            if (striker.isUnit)
                return striker.hasMicroStunChance ? striker.microStunChance.Value : 0f;

            var bonus = TowerPrice.Bonus(striker, options);

            return bonus != null ? bonus.StunChance : 0f;
        }

        private static void Create(GameEntity striker, GameEntity target, GameEntity request)
        {
            var effect = CreateGameEntity.Empty();

            effect.AddOwnerId(striker.id.Value);
            effect.AddTargetId(target.id.Value);
            effect.AddSpawnPosition(request.targetPoint.Value);
            effect.isEffect = true;
            effect.isAttached = true;

            foreach (var property in striker.microStunEffect.Value.Properties)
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
