using Entitas;
using UnityEngine;

namespace Code.Game.Features.Barrier
{
    // A crystal of the ice wall: stands on a cell and stops bodies like a building, but the navigation fields lead
    // through it at a price (LevelArena.Barrier), so a crowd with no other way walks up to it and breaks it.
    [Game] public class Barrier : IComponent { }

    // Every hit takes exactly one point of health, whatever its damage.
    [Game] public class CountsHits : IComponent { }

    // Sprites of a barrier (BarrierViewSystem). Age and BreakAge are mutated in place.
    [Game] public class BarrierView : IComponent
    {
        public Sprite[] Grow;
        public Sprite Whole;
        public Sprite Cracked;
        public Sprite[] Break;
        public float GrowTime;
        public float BreakTime;
        public float Age;
        public float BreakAge;
    }
}
