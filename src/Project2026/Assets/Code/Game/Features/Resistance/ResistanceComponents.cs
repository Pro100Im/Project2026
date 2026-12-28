using Entitas;

namespace Code.Game.Features.Resistance
{ 
    [Game] public class PhysicalResistance : IComponent { public int Value; }
    [Game] public class FrostResistance : IComponent { public int Value; }
    [Game] public class FireResistance : IComponent { public int Value; }
    [Game] public class LightningResistance : IComponent { public int Value; }
    [Game] public class ChaosResistance : IComponent { public int Value; }
    [Game] public class LightResistance : IComponent { public int Value; } // no light damage in the game yet
    [Game] public class ResistanceBonus : IComponent { public int Value; }
}