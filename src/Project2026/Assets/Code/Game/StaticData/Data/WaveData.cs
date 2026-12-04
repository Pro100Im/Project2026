using Code.Game.StaticData.Configs;
using System;

namespace Code.Game.StaticData.Data
{
    [Serializable]
    public class WaveData
    {
        public float Cooldown;
        public EntityConfig[] EntityConfigs;

        // Gold for every enemy still not killed when this wave is called before the field is clear.
        public int EarlyStartGoldPerEnemy;
    }
}