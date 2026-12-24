using System;
using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    [CreateAssetMenu(menuName = "Game/Ability Roster")]
    public class AbilityRoster : ScriptableObject
    {
        public const int SlotCount = 3;

        [SerializeField] private Sprite _emptyIcon;
        [SerializeField] private AbilityRosterEntry[] _abilities = Array.Empty<AbilityRosterEntry>();

        [Tooltip("Seconds an ability slot recharges after its ability is cast.")]
        [field: SerializeField, Min(0f)] public float SlotCooldown { get; private set; } = 3f;

        public Sprite EmptyIcon => _emptyIcon;
        public int Count => _abilities?.Length ?? 0;

        public AbilityRosterEntry Get(int index) => _abilities[index];

        public bool TryGet(AbilityKind kind, out AbilityRosterEntry entry)
        {
            if (_abilities != null)
            {
                for (var i = 0; i < _abilities.Length; i++)
                {
                    if (_abilities[i] == null || _abilities[i].Kind != kind)
                        continue;

                    entry = _abilities[i];
                    return entry.Config != null;
                }
            }

            entry = null;
            return false;
        }
    }

    [Serializable]
    public class AbilityRosterEntry
    {
        [field: SerializeField] public AbilityKind Kind { get; private set; }
        [field: SerializeField] public EntityConfig Config { get; private set; }
        [field: SerializeField] public Sprite Icon { get; private set; }
        [field: SerializeField] public string Title { get; private set; }

        [Tooltip("Battle mana spent when this ability is cast.")]
        [field: SerializeField, Min(0)] public int ManaPrice { get; private set; }
    }
}
