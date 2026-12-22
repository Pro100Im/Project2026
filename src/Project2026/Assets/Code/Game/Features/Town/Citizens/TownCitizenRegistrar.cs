using Code.Infrastructure.View.Registrars;
using UnityEngine;

namespace Code.Game.Features.Town.Citizens
{
    public class TownCitizenRegistrar : TownEntityComponentRegistrar
    {
        [SerializeField] private TownCitizenView _view;

        public override void RegisterComponents() => Entity.AddTownCitizenView(_view);

        public override void UnregisterComponents()
        {
            if (Entity.hasTownCitizenView)
                Entity.RemoveTownCitizenView();
        }
    }
}
