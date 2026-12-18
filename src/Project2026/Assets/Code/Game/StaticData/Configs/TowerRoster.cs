using Code.Game.Features.Town;
using System;
using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    [CreateAssetMenu(menuName = "Game/Tower Roster")]
    public class TowerRoster : ScriptableObject
    {
        [SerializeField] private TowerRosterEntry[] _towers = Array.Empty<TowerRosterEntry>();

        [Tooltip("Town building that opens tower upgrades past level 1.")]
        [SerializeField] private BuildingType _upgradeRequiredBuilding = BuildingType.Towers;
        [SerializeField] private int _upgradeRequiredBuildingLevel = 2;

        public int Count => _towers?.Length ?? 0;
        public BuildingType UpgradeRequiredBuilding => _upgradeRequiredBuilding;
        public int UpgradeRequiredBuildingLevel => _upgradeRequiredBuildingLevel;

        public TowerRosterEntry Get(int index) => _towers[index];
    }

    [Serializable]
    public class TowerRosterEntry
    {
        [field: SerializeField] public TowerKind Kind { get; private set; }
        [field: SerializeField] public EntityConfig Config { get; private set; }

        [Tooltip("Available without any research.")]
        [field: SerializeField] public bool UnlockedByDefault { get; private set; }

        [Tooltip("Battle gold spent to build this tower on a slot.")]
        [field: SerializeField, Min(0)] public int BuildPrice { get; private set; }
    }
}
