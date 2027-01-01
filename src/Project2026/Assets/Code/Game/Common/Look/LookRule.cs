using UnityEngine;

namespace Code.Game.Common.Look
{
    /// <summary>One rule for everybody who walks: which way a figure looks when it moves along a direction.</summary>
    public static class LookRule
    {
        // The gap between the two keeps a figure on a diagonal from turning back and forth.
        private const float TurnFromSide = 1.2f; // to the face or the back: steeper than about 50 degrees
        private const float TurnToSide = 0.85f;  // back to the side: flatter than about 40 degrees

        public static LookDirection Resolve(LookDirection current, Vector2 direction)
        {
            var limit = current == LookDirection.Side ? TurnFromSide : TurnToSide;

            if (Mathf.Abs(direction.y) <= Mathf.Abs(direction.x) * limit)
                return LookDirection.Side;

            return direction.y > 0f ? LookDirection.Up : LookDirection.Down;
        }
    }
}
