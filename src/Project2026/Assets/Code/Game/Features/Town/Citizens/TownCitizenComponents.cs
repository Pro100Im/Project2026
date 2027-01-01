using Code.Game.Common.Look;
using Entitas;
using UnityEngine;

namespace Code.Game.Features.Town.Citizens
{
    [Town] public class TownCitizen : IComponent { }
    [Town] public class TownCitizenStateComponent : IComponent { public TownCitizenState Value; }
    [Town] public class TownCitizenTimer : IComponent { public float Value; }
    [Town] public class TownCitizenPosition : IComponent { public Vector2 Value; } // where the feet are
    [Town] public class TownCitizenFacingLeft : IComponent { }
    [Town] public class TownCitizenLook : IComponent { public LookDirection Value; }
    [Town] public class TownCitizenRepairSpot : IComponent { public int Value; } // index in TownWalkMap.Spots
    [Town] public class TownCitizenViewComponent : IComponent { public TownCitizenView Value; }

    // The buffer is allocated once per citizen and refilled by TownWalkMap.TryFindPath.
    [Town] public class TownCitizenPath : IComponent
    {
        public Vector2[] Points;
        public int Length;
        public int Index;
    }

    [Town] public class TownWalkAreaComponent : IComponent { public TownWalkArea Value; }
    [Town] public class TownWalkMapComponent : IComponent { public TownWalkMap Value; }

    public enum TownCitizenState
    {
        Idle,
        Walk,
        Repair
    }
}
