using Code.Game.Features.Speed.Systems;
using Code.Infrastructure.Systems;

namespace Code.Game.Features.Speed
{
    public class GameSpeedFeature : Feature
    {
        public GameSpeedFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<GameSpeedSystem>());
            Add(systemFactory.Create<AnimatorSpeedSystem>());
        }
    }
}
