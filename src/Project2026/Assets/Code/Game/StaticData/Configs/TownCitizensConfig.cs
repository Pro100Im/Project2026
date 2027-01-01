using Code.Game.Common.Look;
using Code.Infrastructure.View;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    [CreateAssetMenu(menuName = "Town/TownCitizensConfig")]
    public class TownCitizensConfig : ScriptableObject
    {
        [field: SerializeField] public TownEntityBehaviour Prefab { get; private set; }

        // Index is the level of Houses; the last value is used for every higher level.
        [field: SerializeField] public int[] CountByHousesLevel { get; private set; } = { 0, 4, 8, 12 };

        [field: Header("Behaviour")]
        [field: SerializeField] public float Speed { get; private set; } = 0.7f;
        [field: SerializeField] public Vector2 IdleDuration { get; private set; } = new(1f, 4f);
        [field: SerializeField] public Vector2 RepairDuration { get; private set; } = new(4f, 8f);
        [field: SerializeField, Range(0f, 1f)] public float RepairChance { get; private set; } = 0.4f;

        [field: Header("Walk map")]
        [field: SerializeField] public float BodyRadius { get; private set; } = 0.1f;
        [field: SerializeField] public float EdgeInset { get; private set; } = 0.15f;

        [field: Header("Animation")]
        [field: SerializeField] public TownCitizenAnimation Idle { get; private set; }
        [field: SerializeField] public TownCitizenAnimation Walk { get; private set; }
        [field: SerializeField] public TownCitizenAnimation WalkToRepair { get; private set; }
        [field: SerializeField] public TownCitizenAnimation Repair { get; private set; }

        public int GetCount(int housesLevel)
        {
            if (CountByHousesLevel == null || CountByHousesLevel.Length == 0)
                return 0;

            return CountByHousesLevel[Mathf.Clamp(housesLevel, 0, CountByHousesLevel.Length - 1)];
        }
    }

    [Serializable]
    public class TownCitizenAnimation
    {
        [field: SerializeField] public Sprite[] Frames { get; private set; } = Array.Empty<Sprite>();

        // From the front and from behind. Empty: the side is shown instead.
        [field: SerializeField] public Sprite[] FramesDown { get; private set; } = Array.Empty<Sprite>();
        [field: SerializeField] public Sprite[] FramesUp { get; private set; } = Array.Empty<Sprite>();

        [field: SerializeField] public float Fps { get; private set; } = 8f;

        public Sprite[] GetFrames(LookDirection look)
        {
            var frames = look switch
            {
                LookDirection.Down => FramesDown,
                LookDirection.Up => FramesUp,
                _ => Frames
            };

            return frames.Length > 0 ? frames : Frames;
        }
    }
}
