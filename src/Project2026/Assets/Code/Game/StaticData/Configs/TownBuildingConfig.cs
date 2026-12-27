using Code.Game.Features.Town;
using Code.Infrastructure.View;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    public enum TownResource
    {
        None,
        Gold,
        Stone,
        Crystal,
        Wood,
        Knowledge
    }

    [CreateAssetMenu(menuName = "Town/TownBuildingConfig")]
    public class TownBuildingConfig : ScriptableObject
    {
        [field: SerializeField] public BuildingType Type { get; private set; }
        [field: SerializeField] public string Title { get; private set; }
        [field: SerializeField] public TownResource Resource { get; private set; }
        // Workers bring the resource to the castle; empty means it comes by the production interval.
        [field: SerializeField] public TownWorkerConfig Worker { get; private set; }
        [field: SerializeField] public Color GainColor { get; private set; } = Color.white;
        [field: SerializeField] public EntityBehaviour BuildEffectPrefab { get; private set; }
        [field: SerializeField] public Vector3 BuildEffectOffset { get; private set; }
        [field: SerializeField] public float BuildEffectScale { get; private set; } = 1f;
        [field: SerializeField] public float BuildEffectDuration { get; private set; } = 1.2f;
        [field: SerializeField] public TownBuildingLevelData[] Levels { get; private set; }

        // Short animations played now and then, by the static sprite they belong to; a building may show several sprites.
        [field: SerializeField] public TownRestIdle[] RestIdles { get; private set; } = Array.Empty<TownRestIdle>();

        public bool TryGetProduction(int level, out float interval, out int amount)
        {
            interval = 0f;
            amount = 0;

            var index = level - 1;

            if (index < 0 || Levels == null || index >= Levels.Length)
                return false;

            var data = Levels[index];
            interval = data.ProductionInterval;
            amount = data.ProductionAmount;

            return amount > 0 && (interval > 0f || Worker);
        }

        public int GetWorkerCount(int level) =>
            Levels != null && level > 0 && level <= Levels.Length ? Levels[level - 1].WorkerCount : 0;
    }

    [Serializable]
    public class TownBuildingLevelData
    {
        [field: SerializeField] public string Title { get; private set; }
        [field: SerializeField] public Sprite Icon { get; private set; }

        // Frames looped on the building in the town; empty means the building is static.
        [field: SerializeField] public Sprite[] IdleFrames { get; private set; } = Array.Empty<Sprite>();
        [field: SerializeField] public float IdleFps { get; private set; } = 8f;

        [field: SerializeField] public float ProductionInterval { get; private set; }
        [field: SerializeField] public int ProductionAmount { get; private set; } // per interval, or per trip of a worker
        [field: SerializeField] public int WorkerCount { get; private set; }
        [field: SerializeField] public TownCost Cost { get; private set; }

        // Another building the town needs first; level 0 means no requirement.
        [field: SerializeField] public BuildingType RequiredBuilding { get; private set; }
        [field: SerializeField] public int RequiredBuildingLevel { get; private set; }
    }

    [Serializable]
    public class TownRestIdle
    {
        [field: SerializeField] public Sprite Rest { get; private set; } // shown between the plays
        [field: SerializeField] public Sprite[] Frames { get; private set; } = Array.Empty<Sprite>();
        [field: SerializeField] public float Fps { get; private set; } = 8f;
        [field: SerializeField] public float PauseMin { get; private set; } = 6f;
        [field: SerializeField] public float PauseMax { get; private set; } = 14f;
    }

    [Serializable]
    public struct TownCost
    {
        public int Gold;
        public int Stone;
        public int Crystal;
        public int Wood;
        public int Knowledge;

        public readonly bool IsFree => Gold <= 0 && Stone <= 0 && Crystal <= 0 && Wood <= 0 && Knowledge <= 0;
    }
}
