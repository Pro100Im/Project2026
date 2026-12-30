using Code.Game.Features.Level;
using UnityEngine;

namespace Code.Game.Features.Effect
{
    /// <summary>
    /// Changes the look of a unit without changing its view: the animator controller, the size and the bounds.
    /// The own look waits in PolymorphOrigin.
    /// </summary>
    public static class PolymorphLookHelper
    {
        public static void Apply(GameEntity unit, PolymorphLook look, LevelArena arena)
        {
            if (!unit.hasAnimator || unit.animator.Value == null || look.Controller == null)
                return;

            var animator = unit.animator.Value;
            var visual = animator.transform;
            var bounds = unit.hasBounds ? unit.bounds.Value.transform : null;

            if (!unit.hasPolymorphOrigin)
                unit.AddPolymorphOrigin(
                    animator.runtimeAnimatorController,
                    visual.localScale,
                    bounds != null ? bounds.localPosition : Vector3.zero,
                    bounds != null ? bounds.localScale : Vector3.one,
                    look.HpBarHeight);

            SetController(animator, look.Controller);
            visual.localScale = new Vector3(look.VisualScale, look.VisualScale, look.VisualScale);

            if (bounds != null)
            {
                bounds.localPosition = look.BoundsPosition;
                bounds.localScale = new Vector3(look.BoundsScale.x, look.BoundsScale.y, 1f);
            }

            SetViewOffset(unit, arena, look.ViewOffset);
        }

        /// <param name="arena">Null when the unit is leaving the level: only its view matters then.</param>
        public static void Restore(GameEntity unit, LevelArena arena)
        {
            if (!unit.hasPolymorphOrigin)
                return;

            var origin = unit.polymorphOrigin;

            if (unit.hasAnimator && unit.animator.Value != null)
            {
                SetController(unit.animator.Value, origin.Controller);
                unit.animator.Value.transform.localScale = origin.VisualScale;
            }

            if (unit.hasBounds && unit.bounds.Value != null)
            {
                unit.bounds.Value.transform.localPosition = origin.BoundsPosition;
                unit.bounds.Value.transform.localScale = origin.BoundsScale;
            }

            if (unit.hasMovementOffset)
                SetViewOffset(unit, arena, unit.movementOffset.Value);

            unit.RemovePolymorphOrigin();
        }

        private static void SetController(UnityEngine.Animator animator, RuntimeAnimatorController controller)
        {
            var speed = animator.speed;

            animator.runtimeAnimatorController = controller;
            animator.speed = speed; // the speed of the battle must survive the change
        }

        private static void SetViewOffset(GameEntity unit, LevelArena arena, Vector2 offset)
        {
            if (arena != null && unit.hasSimSlot)
                arena.UnitViewOffset[unit.simSlot.Value] = offset;
        }
    }
}
