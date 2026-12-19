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
}
