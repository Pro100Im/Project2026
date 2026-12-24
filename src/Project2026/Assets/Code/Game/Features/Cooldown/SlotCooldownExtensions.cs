namespace Code.Game.Features.Cooldown
{
    // A used HUD slot (unit or ability) recharges on its own; the other slots stay ready.
    public static class SlotCooldownExtensions
    {
        public static bool IsOnCooldown(this GameEntity slot) =>
            slot.hasCooldown && slot.cooldown.Value > 0f;
    }
}
