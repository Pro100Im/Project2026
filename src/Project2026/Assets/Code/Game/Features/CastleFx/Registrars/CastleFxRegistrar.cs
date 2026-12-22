using Code.Infrastructure.View.Registrars;
using UnityEngine;

namespace Code.Game.Features.CastleFx.Registrars
{
    public class CastleFxRegistrar : EntityComponentRegistrar
    {
        [SerializeField] private SpriteRenderer[] _slots;
        [SerializeField] private Transform _motion;

        public override void RegisterComponents()
        {
            for (var i = 0; i < _slots.Length; i++)
            {
                if (_slots[i] != null)
                    _slots[i].enabled = false;
            }

            Entity.AddCastleFxSlots(_slots, _motion, _motion != null ? _motion.localPosition : Vector3.zero);
        }

        public override void UnregisterComponents()
        {
            if (Entity.hasCastleFxSlots)
                Entity.RemoveCastleFxSlots();
        }
    }
}
