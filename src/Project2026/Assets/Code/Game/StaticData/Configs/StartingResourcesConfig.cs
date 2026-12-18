using UnityEngine;

namespace Code.Game.StaticData.Configs
{
    // Town resources a new (or reset) player starts with.
    [CreateAssetMenu(menuName = "Game/Starting Resources")]
    public class StartingResourcesConfig : ScriptableObject
    {
        public const int DefaultAmount = 100;

        [SerializeField, Min(0)] private int _gold = DefaultAmount;
        [SerializeField, Min(0)] private int _stone = DefaultAmount;
        [SerializeField, Min(0)] private int _crystal = DefaultAmount;
        [SerializeField, Min(0)] private int _wood = DefaultAmount;
        [SerializeField, Min(0)] private int _knowledge = DefaultAmount;

        public int Gold => _gold;
        public int Stone => _stone;
        public int Crystal => _crystal;
        public int Wood => _wood;
        public int Knowledge => _knowledge;
    }
}
