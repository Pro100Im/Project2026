using Code.Game.Common.Time;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Tower.Systems
{
    /// <summary>
    /// Picks the sprite of every animated tower. The frame is a function of the tower's attack entity
    /// (its cooldown counts down from the tower's AttackCooldown, the shot leaves after AttackDuration):
    /// windup → shot → recharge spread over what is left of the cooldown; no attack → idle loop.
    /// </summary>
    public class TowerAnimationSystem : IExecuteSystem
    {
        private const float IdlePhaseStep = 0.37f;

        private readonly ITimeService _timeService;

        private readonly IGroup<GameEntity> _towers;
        private readonly IGroup<GameEntity> _attacks;

        private readonly List<GameEntity> _towersBuffer = new(32);
        private readonly List<GameEntity> _attacksBuffer = new(86);

        private float _idleTime;

        public TowerAnimationSystem(ITimeService timeService)
        {
            _timeService = timeService;

            var game = Contexts.sharedInstance.game;

            _towers = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.Id,
                    GameMatcher.Tower,
                    GameMatcher.TowerAnim,
                    GameMatcher.SpriteRenderer));

            _attacks = game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.OwnerId,
                    GameMatcher.Cooldown,
                    GameMatcher.Duration,
                    GameMatcher.RangeAttack));
        }

        public void Execute()
        {
            _idleTime += _timeService.DeltaTime;

            var attacks = _attacks.GetEntities(_attacksBuffer);
            var towers = _towers.GetEntities(_towersBuffer);

            for (var i = 0; i < towers.Count; i++)
            {
                var tower = towers[i];
                var anim = tower.towerAnim;
                var attack = FindAttack(attacks, tower.id.Value);

                var frame = attack != null && tower.hasAttackCooldown && tower.hasAttackDuration
                    ? AttackFrame(anim, tower.attackCooldown.Value, tower.attackDuration.Value, attack.cooldown.Value)
                    : null;

                if (frame == null)
                    frame = IdleFrame(anim, tower.id.Value);

                if (frame == null)
                    continue;

                var renderer = tower.spriteRenderer.Value;

                if (tower.hasSprite && tower.sprite.Value == frame)
                    continue;

                tower.ReplaceSprite(frame);
                renderer.sprite = frame;
            }
        }

        private static GameEntity FindAttack(List<GameEntity> attacks, int ownerId)
        {
            for (var i = 0; i < attacks.Count; i++)
            {
                if (attacks[i].ownerId.Value == ownerId)
                    return attacks[i];
            }

            return null;
        }

        private Sprite IdleFrame(TowerAnim anim, int id)
        {
            var idle = anim.Idle;

            if (idle == null || idle.Length == 0)
                return null;

            // Towers are out of step with each other.
            var index = (int)((_idleTime * anim.IdleFps) + (id * IdlePhaseStep * idle.Length));

            return idle[index % idle.Length];
        }

        private static Sprite AttackFrame(TowerAnim anim, float cooldown, float duration, float cooldownLeft)
        {
            var elapsed = cooldown - cooldownLeft;

            if (elapsed < duration)
                return Frame(anim.Windup, duration > 0f ? elapsed / duration : 1f);

            var sinceShot = elapsed - duration;
            var shotLength = anim.Shot != null && anim.ShotFps > 0f ? anim.Shot.Length / anim.ShotFps : 0f;
            var rechargeLength = cooldown - duration - shotLength;

            // A cooldown too short for the shot clip: the clip is squeezed into it, there is no recharge.
            if (rechargeLength <= 0f)
                return Frame(anim.Shot, cooldown > duration ? sinceShot / (cooldown - duration) : 1f);

            if (sinceShot < shotLength)
                return Frame(anim.Shot, sinceShot / shotLength);

            return Frame(anim.Recharge, (sinceShot - shotLength) / rechargeLength);
        }

        private static Sprite Frame(Sprite[] clip, float progress)
        {
            if (clip == null || clip.Length == 0)
                return null;

            return clip[Mathf.Clamp((int)(progress * clip.Length), 0, clip.Length - 1)];
        }
    }
}
