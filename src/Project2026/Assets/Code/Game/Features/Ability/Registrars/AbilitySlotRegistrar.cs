using Code.Game.Common.Entity;
using Code.Game.StaticData.Configs;
using UnityEngine;

namespace Code.Game.Features.Ability.Registrars
{
    public class AbilitySlotRegistrar : MonoBehaviour
    {
        private void Awake()
        {
            for (var i = 0; i < AbilityRoster.SlotCount; i++)
                CreateSlot(i);
        }

        private static void CreateSlot(int index)
        {
            var slot = CreateGameEntity.Empty();
            slot.AddAbilitySlot(index);
        }
    }
}
