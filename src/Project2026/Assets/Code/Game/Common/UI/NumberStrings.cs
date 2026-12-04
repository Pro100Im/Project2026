namespace Code.Game.Common.UI
{
    // HUD counters change many times a second: their texts come from a table built once.
    public static class NumberStrings
    {
        private const int Count = 1000;

        private static readonly string[] Cache = Build();

        public static string Get(int value) =>
            (uint)value < Count ? Cache[value] : value.ToString();

        private static string[] Build()
        {
            var cache = new string[Count];

            for (var i = 0; i < Count; i++)
                cache[i] = i.ToString();

            return cache;
        }
    }
}
