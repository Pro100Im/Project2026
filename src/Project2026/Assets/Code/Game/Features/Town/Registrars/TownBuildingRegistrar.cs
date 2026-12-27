using Code.Game.Features.Town.Views;
using Code.Game.StaticData.Configs;
using Code.Infrastructure.View.Registrars;
using UnityEngine;

namespace Code.Game.Features.Town.Registrars
{
    public class TownBuildingRegistrar : TownEntityComponentRegistrar
    {
        [SerializeField] private TownBuildingConfig _config;
        [SerializeField] private TownView _view;

        public override void RegisterComponents()
        {
            Entity.isTownBuilding = true;
            Entity.AddTownBuildingType(_config.Type);
            Entity.AddTownBuildingLevel(0);
            Entity.AddTownBuildingMaxLevel(_config.Levels.Length);
            Entity.AddTownBuildingConfig(_config);
            Entity.AddTownView(_view);

            if (_config.RestIdles.Length > 0)
                Entity.AddTownRestIdleViews(new TownRestIdleView[_view.Renderers.Count]);

            if (_config.Resource != TownResource.None)
            {
                Entity.AddTownBuildingWorkers(1);
                Entity.AddTownProductionCooldown(0f);
            }
        }

        public override void UnregisterComponents()
        {
            Entity.isTownBuilding = false;

            if (Entity.hasTownBuildingType)
                Entity.RemoveTownBuildingType();
            if (Entity.hasTownBuildingLevel)
                Entity.RemoveTownBuildingLevel();
            if (Entity.hasTownBuildingMaxLevel)
                Entity.RemoveTownBuildingMaxLevel();
            if (Entity.hasTownBuildingConfig)
                Entity.RemoveTownBuildingConfig();
            if (Entity.hasTownView)
                Entity.RemoveTownView();
            if (Entity.hasTownBuildingWorkers)
                Entity.RemoveTownBuildingWorkers();
            if (Entity.hasTownProductionCooldown)
                Entity.RemoveTownProductionCooldown();
            if (Entity.hasTownResourceGained)
                Entity.RemoveTownResourceGained();
            if (Entity.hasTownBuildingShake)
                Entity.RemoveTownBuildingShake();
            if (Entity.hasTownResourceGainPosition)
                Entity.RemoveTownResourceGainPosition();
            if (Entity.hasTownBuildEffectTargets)
                Entity.RemoveTownBuildEffectTargets();
            if (Entity.hasTownRestIdleViews)
                Entity.RemoveTownRestIdleViews();
            if (Entity.hasSpriteLoop)
                Entity.RemoveSpriteLoop();

            Entity.isTownBuildingBuilt = false;
        }
    }
}
