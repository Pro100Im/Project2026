using Code.Game.Features.Town;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    [CreateAssetMenu(menuName = "Game/Tower Roster")]
    public class TowerRoster : ScriptableObject
    {
        [SerializeField] private TowerRosterEntry[] _towers = Array.Empty<TowerRosterEntry>();

        public int Count => _towers?.Length ?? 0;

        public TowerRosterEntry Get(int index) => _towers[index];
    }

    [Serializable]
    public class TowerRosterEntry
    {
        [field: SerializeField] public TowerKind Kind { get; private set; }
        [field: SerializeField] public EntityConfig Config { get; private set; }

        [Tooltip("Available in battle without its town building.")]
        [field: SerializeField] public bool UnlockedByDefault { get; private set; }

        [Tooltip("Town building that makes this tower available in battle.")]
        [field: SerializeField] public BuildingType RequiredBuilding { get; private set; }

        [Tooltip("Battle gold spent to build this tower on a slot.")]
        [field: SerializeField, Min(0)] public int BuildPrice { get; private set; }
    }
}
