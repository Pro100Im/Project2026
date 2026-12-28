using Code.Game.Features.Research.Systems;
using Code.Game.Features.Wave.Systems;
using Code.Infrastructure.Systems;

namespace Code.Game.Features.Wave
{
    public class WaveFeature : Feature
    {
        public WaveFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<WaveInitSystem>());
            Add(systemFactory.Create<WaveEarlyStartBonusSystem>());
            Add(systemFactory.Create<WaveStartSystem>());
            Add(systemFactory.Create<AddBonusPigSystem>());
            Add(systemFactory.Create<WaveProgressSystem>());
            Add(systemFactory.Create<WaveHudSystem>());
        }
    }
}