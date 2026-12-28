using Code.Infrastructure.View.Registrars;
using Code.Meta.Features.Town;
using UnityEngine;

namespace Code.Game.Features.Town.Registrars
{
    public class TownBestiaryMenuRegistrar : TownEntityComponentRegistrar
    {
        [SerializeField] private TownBestiaryMenu _townBestiaryMenu;
        [SerializeField] private TownBestiaryDetails _townBestiaryDetails;

        public override void RegisterComponents()
        {
            Entity.AddTownBestiaryMenu(_townBestiaryMenu);
            Entity.AddTownBestiaryDetails(_townBestiaryDetails);
            Entity.AddTownBestiaryPage(0);
        }

        public override void UnregisterComponents()
        {
            if (Entity.hasTownBestiaryMenu)
                Entity.RemoveTownBestiaryMenu();

            if (Entity.hasTownBestiaryDetails)
                Entity.RemoveTownBestiaryDetails();

            if (Entity.hasTownBestiaryDetailsIndex)
                Entity.RemoveTownBestiaryDetailsIndex();

            if (Entity.hasTownBestiaryPage)
                Entity.RemoveTownBestiaryPage();

            Entity.isTownBestiaryMenuOpened = false;
        }
    }
}
