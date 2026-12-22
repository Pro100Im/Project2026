using Entitas;
using UnityEngine;

namespace Code.Game.Features.Town.Workers
{
    // A worker also has the position, path, side and view components of a citizen, but not the TownCitizen flag.
    [Town] public class TownWorker : IComponent { }
    [Town] public class TownWorkerStateComponent : IComponent { public TownWorkerState Value; }
    [Town] public class TownWorkerTimer : IComponent { public float Value; } // what is left of the current state
    [Town] public class TownWorkerMapVersion : IComponent { public int Value; } // TownWalkMap.Version the path was found on

    [Town] public class TownWorkerInside : IComponent { } // works, or goes to work, inside the building

    [Town] public class TownWorkerHome : IComponent
    {
        public BuildingType Building;
        public int Slot;
    }

    // On a building: where to show its gain when it is not received at the building itself.
    [Town] public class TownResourceGainPosition : IComponent { public Vector2 Value; }

    // On a building while it twitches from a strike inside.
    [Town] public class TownBuildingShake : IComponent
    {
        public Vector3 Origin;
        public float Left;
    }

    public enum TownWorkerState
    {
        Work,
        Carry,
        Return
    }
}
