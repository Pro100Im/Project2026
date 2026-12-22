using Code.Infrastructure.View.Registrars;
using UnityEngine;

namespace Code.Game.Features.Town.Citizens
{
    public class TownWalkAreaRegistrar : TownEntityComponentRegistrar
    {
        [SerializeField] private TownWalkArea _area;

        public override void RegisterComponents() => Entity.AddTownWalkArea(_area);

        public override void UnregisterComponents()
        {
            if (Entity.hasTownWalkArea)
                Entity.RemoveTownWalkArea();
            if (Entity.hasTownWalkMap)
                Entity.RemoveTownWalkMap();
        }
    }
}
