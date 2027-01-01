using Code.Game.Common.Look;
using UnityEngine;

namespace Code.Game.Features.Town.Citizens
{
    /// <summary>Turns citizens and workers of the town.</summary>
    public static class TownCitizenTurn
    {
        private const float Threshold = 0.05f;

        // A shorter leg of the path, such as the step at a door, would show the other side only for a blink.
        private const float LookThreshold = 0.25f;

        public static void Along(TownEntity citizen, Vector2 offset)
        {
            if (offset.sqrMagnitude > LookThreshold * LookThreshold)
            {
                var look = LookRule.Resolve(citizen.townCitizenLook.Value, offset);

                if (look != citizen.townCitizenLook.Value)
                    citizen.ReplaceTownCitizenLook(look);
            }

            if (Mathf.Abs(offset.x) > Threshold)
                citizen.isTownCitizenFacingLeft = offset.x < 0f;
        }

        public static void ToSide(TownEntity citizen, bool left)
        {
            citizen.ReplaceTownCitizenLook(LookDirection.Side);
            citizen.isTownCitizenFacingLeft = left;
        }
    }
}
