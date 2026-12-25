using Code.Game.Common.Entity;
using Code.Infrastructure.Identifiers;
using UnityEngine;

namespace Code.Game.Features.Attack
{
    public static class BeamHelper
    {
        // A target almost straight above or below the tower does not make it turn back and forth.
        private const float TurnDeadZone = 0.15f;

        /// <summary>Lights the beam of a tower at its current target; BeamSystem moves it and deals the damage.</summary>
        public static void Fire(GameEntity owner)
        {
            var from = GetOrigin(owner);
            var beam = CreateGameEntity.Empty();

            beam.AddId(EntityIdentifier.Next()); // the source of effect requests is looked up by id
            beam.AddOwnerId(owner.id.Value);
            beam.AddTargetId(owner.targetId.Value);
            beam.AddBeam(0f, 0, 0, from, owner.targetPoint.Value);
            beam.AddSpawnPosition(owner.targetPoint.Value);
            beam.AddLightSource(owner.beamAttack.Light);

            if (owner.hasAreaAttack)
                beam.AddAreaAttack(owner.areaAttack.Value);

            // The beam is the source of the debuff, like a projectile.
            if (owner.hasChillEffect)
                beam.AddChillEffect(owner.chillEffect.Value);
        }

        /// <summary>Where the beam leaves the tower (the mouth of the skull, the crystal); it is mirrored together with the sprite.</summary>
        public static Vector2 GetOrigin(GameEntity owner)
        {
            var offset = owner.beamAttack.Offset;
            var position = owner.woldPos.Value;

            if (owner.hasSpriteRenderer && owner.spriteRenderer.Value.flipX)
                offset.x = -offset.x;

            return new Vector2(position.x + offset.x, position.y + offset.y);
        }

        public static void FaceTarget(GameEntity owner, Vector2 target)
        {
            if (!owner.beamAttack.FacesTarget || !owner.hasSpriteRenderer)
                return;

            var dx = target.x - owner.woldPos.Value.x;

            if (Mathf.Abs(dx) < TurnDeadZone)
                return;

            var flip = dx < 0f;
            var renderer = owner.spriteRenderer.Value;

            if (renderer.flipX != flip)
                renderer.flipX = flip;
        }
    }
}
