using Code.Game.Features.NightLight.Systems;
using Code.Infrastructure.Systems;

namespace Code.Game.Features.NightLight
{
    public class NightLightFeature : Feature
    {
        public NightLightFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<NightCycleSystem>());
            // After GameplayFeature (InterpolateUnitViewSystem, LightFlashSystem): lights follow the drawn unit position.
            Add(systemFactory.Create<LightMapRenderSystem>());
        }
    }
}
