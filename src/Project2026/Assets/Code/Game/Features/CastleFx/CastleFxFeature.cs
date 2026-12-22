using Code.Game.Features.CastleFx.Systems;
using Code.Infrastructure.Systems;

namespace Code.Game.Features.CastleFx
{
    public class CastleFxFeature : Feature
    {
        public CastleFxFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<CastleDamageStageSystem>());
            Add(systemFactory.Create<CastleFxSystem>());
        }
    }
}
