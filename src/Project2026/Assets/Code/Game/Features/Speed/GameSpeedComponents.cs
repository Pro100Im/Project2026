using Entitas;

namespace Code.Game.Features.Speed
{
    /// <summary>How fast the battle runs, on the game session: 1 is normal.</summary>
    [Game] public class GameSpeed : IComponent { public float Value; }
    [Input] public class GameSpeedToggleRequested : IComponent { }
}
