using Entitas;

namespace Code.Game.Features.Debaffs
{
    [Game] public class ApplyDebuffRequest : IComponent { }

    [Game] public class ChillDebuff : IComponent { }    
    [Game] public class CombustionDebuff : IComponent { }
    [Game] public class FreezeDebuff : IComponent { }
    [Game] public class BlindDebuff : IComponent { } // moves but does not attack or heal
    [Game] public class BlindImmune : IComponent { } // was blinded a moment ago

    // Takes more damage from everything: Power is the fraction added, Carry what rounding has left of it for the next hit.
    [Game] public class ShockDebuff : IComponent { public float Power; public float Carry; }

    [Game] public class MicroStunDebuff : IComponent { } // stands still, does not attack or heal, a blow it was about to land misses

    [Game] public class PolymorphDebuff : IComponent { } // turned into a pig: walks on to the castle, does not attack or heal

    [Game] public class MoveSlowingDown : IComponent { public float Value; }
    [Game] public class AttackSlowingDown : IComponent { public float Value; }
}