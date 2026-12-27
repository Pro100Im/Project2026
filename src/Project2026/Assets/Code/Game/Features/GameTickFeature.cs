using Code.Game.Features.Ability;
using Code.Game.Features.CastleFx;
using Code.Game.Features.GameSession;
using Code.Game.Features.Hotkeys;
using Code.Game.Features.LevelLoad;
using Code.Game.Features.NightLight;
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
            // Outside GameplayFeature: on pause and game over the aiming marker must go and the cursor come back.
            Add(systemFactory.Create<AbilityAimFeature>());
            // Outside GameplayFeature: on game over the battle stops but the night still fades back to day.
            Add(systemFactory.Create<NightLightFeature>());
            // Outside GameplayFeature too: the castle's fall plays through the defeat pause (it picks its own clock).
            Add(systemFactory.Create<CastleFxFeature>());
        }
    }
}
