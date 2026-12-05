using Code.Game.Features.Hotkeys.Systems;
using Code.Infrastructure.Systems;

namespace Code.Game.Features.Hotkeys
{
    public class HotkeyFeature : Feature
    {
        public HotkeyFeature(ISystemFactory systemFactory)
        {
            Add(systemFactory.Create<HudHotkeySystem>());
        }
    }
}
