using Code.Game.Features.Town.Workers;
using Code.Infrastructure.View;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    [CreateAssetMenu(menuName = "Town/TownWorkerConfig")]
    public class TownWorkerConfig : ScriptableObject
    {
        [field: SerializeField] public TownEntityBehaviour Prefab { get; private set; }

        [field: Header("Round, seconds")]
        [field: SerializeField, Min(0.1f)] public float WorkDuration { get; private set; } = 2f;
        [field: SerializeField, Min(0.1f)] public float RunDuration { get; private set; } = 3.5f; // one way

        // One for each worker. A place too high is drawn behind the building: with the sort axis (0.2, 1) of the
        // renderer keep y + 0.2 * x below -0.28.
        [field: Header("Places, offset of the feet from the center of the building")]
        [field: SerializeField] public TownWorkerPlace[] WorkPlaces { get; private set; } = Array.Empty<TownWorkerPlace>();
        [field: SerializeField] public Vector2 Entrance { get; private set; }

        // Where the workers leave the building for the walk map: those from inside, and those outside whose place has
        // no approach of its own. The last step from it to the place is straight, so keep it in front of the place.
        // Zero means straight down from each place.
        [field: SerializeField] public Vector2 Approach { get; private set; }

        // From the gate of the castle, so the workers of different buildings do not stand in one place.
        [field: SerializeField] public Vector2 DropOffset { get; private set; }

        [field: Header("Work inside")]
        [field: SerializeField, Range(0f, 1f)] public float InsideChance { get; private set; } = 0.5f;
        [field: SerializeField, Min(0)] public int StrikeFrame { get; private set; } = 2; // of Work, from zero
        [field: SerializeField] public float ShakeStrength { get; private set; } = 0.02f;
        [field: SerializeField, Min(0.01f)] public float ShakeDuration { get; private set; } = 0.2f;

        [field: Header("Animation")]
        [field: SerializeField] public TownCitizenAnimation Work { get; private set; }
        [field: SerializeField] public TownCitizenAnimation Carry { get; private set; }
        [field: SerializeField] public TownCitizenAnimation Return { get; private set; }

        // Nobody works outside: a new worker starts inside too, and no places outside are needed.
        public bool IsAlwaysInside => InsideChance >= 1f;

        public float GetDuration(TownWorkerState state) =>
            state == TownWorkerState.Work ? WorkDuration : RunDuration;

        public TownCitizenAnimation GetAnimation(TownWorkerState state) => state switch
        {
            TownWorkerState.Carry => Carry,
            TownWorkerState.Return => Return,
            _ => Work
        };
    }
}
