using Code.Game.Features.GameSession;
using Code.Game.Features.Hotkeys;
using Code.Game.Features.LevelLoad;
using Code.Game.Features.Pause;
using Code.Game.Features.Player;
using Code.Game.Features.Speed;
using Code.Infrastructure.Systems;

namespace Code.Game.Features
{
    public class GameTickFeature : Feature
    {
        public GameTickFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<LevelLoadFeature>());
            Add(systemFactory.Create<GameSessionFeature>());
            Add(systemFactory.Create<HotkeyFeature>());
            Add(systemFactory.Create<PauseFeature>());
            Add(systemFactory.Create<GameSpeedFeature>());
            Add(systemFactory.Create<PlayerFeature>());
            Add(systemFactory.Create<GameplayFeature>());
        }
    }
}
