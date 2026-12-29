using Code.Game.Features.Barrier.Systems;
using Code.Infrastructure.Systems;

namespace Code.Game.Features.Barrier
{
    public class BarrierFeature : Feature
    {
        public BarrierFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<BarrierMeltSystem>());
            Add(systemFactory.Create<BarrierViewSystem>());
        }
    }
}
