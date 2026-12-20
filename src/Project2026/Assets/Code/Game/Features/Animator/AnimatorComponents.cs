using Entitas;
using UnityEngine;

namespace Code.Game.Features.Animator
{
    // Sprite frames looped on the entity's SpriteRenderer by SpriteLoopSystem.
    [Game] public class SpriteLoop : IComponent
    {
        public Sprite[] Frames;
        public float Fps;
    }

    // Sprite frames played once on the entity's SpriteRenderer by SpriteOnceSystem; Time is how long it has played.
    [Game] public class SpriteOnce : IComponent
    {
        public Sprite[] Frames;
        public float Fps;
        public float Time;
    }
}
