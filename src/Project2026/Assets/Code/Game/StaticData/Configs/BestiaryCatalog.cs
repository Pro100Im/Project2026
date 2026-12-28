using Code.Game.Features.Enemy;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    // The pages of the bestiary, in book order. Stats are read from the battle configs.
    [CreateAssetMenu(menuName = "Game/Bestiary Catalog")]
    public class BestiaryCatalog : ScriptableObject
    {
        public const int EntriesPerSpread = 6;

        [SerializeField] private BestiaryEntry[] _entries = Array.Empty<BestiaryEntry>();

        public int Count => _entries?.Length ?? 0;
        public int SpreadCount => Mathf.Max(1, (Count + EntriesPerSpread - 1) / EntriesPerSpread);

        public BestiaryEntry Get(int index) => _entries[index];
    }

    [Serializable]
    public class BestiaryEntry
    {
        [field: SerializeField] public EnemyKind Kind { get; private set; }
        [field: SerializeField] public EntityConfig Config { get; private set; }
        [field: SerializeField] public Sprite Portrait { get; private set; }
        [field: SerializeField] public string Title { get; private set; }
    }
}
