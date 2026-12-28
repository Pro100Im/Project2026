using Code.Game.Common.Render;
using Code.Game.Features.Level;
using Code.Game.StaticData.Configs;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Rewards.Systems
{
    /// <summary>
    /// Draws the coins, meat and mana potions of every kill reward as one batched mesh (one draw call, no GameObjects, no particles).
    /// A coin keeps no state: its jump, bounces, spin frame, sparkle and fade are computed from the burst's seed,
    /// the coin index and the burst age, so the whole effect costs two small components per kill.
    /// Atlas cells (see Tools/Rewards/generate_coin.py): 0..5 spin, 6..9 sparkle, 10 shadow, 11..16 meat turning,
    /// 17..22 mana potion turning. Meat and potions move like a coin, but have their own size and no sparkle.
    /// </summary>
    public class CoinBurstRenderSystem : IExecuteSystem, ITearDownSystem
    {
        private const int SpinFrames = 6;
        private const int SparkFirstCell = 6;
        private const int SparkFrames = 4;
        private const int ShadowCell = 10;
        private const int MealFirstCell = 11;
        private const int MealFrames = 6;
        private const int ManaFirstCell = 17;
        private const int ManaFrames = 6;
        private const int QuadsPerCoin = 3; // shadow, coin, sparkle
        private const int Bounces = 3;      // the first jump and two bounces

        private const float MaxStartDelay = 0.08f;
        private const float BounceDrag = 0.55f;     // sideways speed kept after a landing
        private const float DepthSpread = 0.35f;    // up/down drift on the ground, part of the sideways speed
        private const float SpinRate = 14f;         // frames per second in the air
        private const float SquashTime = 0.07f;
        private const float SquashAmount = 0.25f;
        private const float PopInTime = 0.05f;
        private const float SparkTime = 0.24f;
        private const float SparkDelaySpread = 0.12f;
        private const float FadeTime = 0.25f;
        private const float ShadowFadeHeight = 1.2f;

        private readonly BattleOverlayConfig _config;
        private readonly IGroup<GameEntity> _bursts;
        private readonly List<GameEntity> _buffer = new(LevelBuffers.DefaultCapacity);

        private BatchedQuadMesh _mesh;

        public CoinBurstRenderSystem(BattleOverlayConfig config)
        {
            _config = config;
            _bursts = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.CoinBurst,
                    GameMatcher.CoinBurstAge,
                    GameMatcher.SpawnPosition));
        }

        public void Execute()
        {
            if (!EnsureMesh())
                return;

            var bursts = _bursts.GetEntities(_buffer);
            var duration = Mathf.Max(FadeTime, _config.CoinDuration);
            var maxCoins = Mathf.Max(1, _config.MaxCoinsPerBurst);

            _mesh.Begin();

            for (var i = 0; i < bursts.Count; i++)
            {
                var burst = bursts[i];

                if (burst.isDestructed)
                    continue;

                var age = burst.coinBurstAge.Value;
                var fade = 1f - Mathf.Clamp01((age - (duration - FadeTime)) / FadeTime);
                var wanted = burst.coinBurst.Count + burst.coinBurst.MealCount + burst.coinBurst.ManaCount;
                var origin = burst.spawnPosition.Value;

                if (wanted <= 0)
                    continue;

                // Over the limit coins, meat and potions are cut in proportion.
                var count = Mathf.Min(wanted, maxCoins);
                var mealCount = burst.coinBurst.MealCount * count / wanted;
                var manaCount = burst.coinBurst.ManaCount * count / wanted;

                if (!DrawBurst(origin, burst.coinBurst.Seed, count, mealCount, manaCount, age, fade))
                    break; // full: drop the rest this frame
            }

            _mesh.End();
        }

        public void TearDown()
        {
            _mesh?.Dispose();
            _mesh = null;
        }

        private bool DrawBurst(Vector3 origin, int seed, int count, int mealCount, int manaCount, float age, float fade)
        {
            var gravity = Mathf.Max(0.01f, _config.CoinGravity);
            var restitution = Mathf.Clamp(_config.CoinBounce, 0f, 0.95f);
            var alpha = (byte)(fade * 255f);
            var notMealCount = count - mealCount;

            for (var c = 0; c < count; c++)
            {
                var state = (uint)seed + ((uint)c * 0x9E3779B9u);

                // Exactly mealCount of the pieces are meat, spread evenly; manaCount of the others are potions, spread the same way.
                var mealBefore = c * mealCount / count;
                var isMeal = (c + 1) * mealCount / count > mealBefore;
                var other = c - mealBefore;
                var isMana = !isMeal && (other + 1) * manaCount / notMealCount > other * manaCount / notMealCount;
                var half = (isMeal ? _config.MealSize : isMana ? _config.ManaSize : _config.CoinSize) * 0.5f;
                var firstCell = isMeal ? MealFirstCell : isMana ? ManaFirstCell : 0;
                var frames = isMeal ? MealFrames : isMana ? ManaFrames : SpinFrames;

                var time = age - (Next(ref state) * MaxStartDelay);
                // Coins fan out evenly to both sides, each with its own jitter.
                var side = (((c + Next(ref state)) / count) * 2f) - 1f;
                var speedX = side * _config.CoinSpreadSpeed;
                var speedY = ((Next(ref state) * 2f) - 1f) * _config.CoinSpreadSpeed * DepthSpread;
                var jump = Mathf.Lerp(_config.CoinJumpSpeed.x, _config.CoinJumpSpeed.y, Next(ref state));
                var spinPhase = Next(ref state) * frames;
                var sparkDelay = Next(ref state) * SparkDelaySpread;

                if (time < 0f)
                    continue;

                // Ballistic jump and bounces, in closed form per segment.
                var height = 0f;
                var travel = 0f;        // time-weighted sideways travel (drag after each landing)
                var airborne = false;
                var sinceLanding = float.MaxValue;
                var left = time;
                var up = jump;
                var drag = 1f;

                for (var b = 0; b < Bounces; b++)
                {
                    var flight = 2f * up / gravity;

                    if (left < flight)
                    {
                        height = (up * left) - (0.5f * gravity * left * left);
                        travel += left * drag;
                        airborne = true;
                        break;
                    }

                    travel += flight * drag;
                    left -= flight;
                    sinceLanding = left;
                    up *= restitution;
                    drag *= BounceDrag;
                }

                var x = origin.x + (speedX * travel);
                var groundY = origin.y + (speedY * travel);

                // Shadow on the ground: smaller and lighter while the coin is high.
                var lift = Mathf.Clamp01(height / ShadowFadeHeight);
                var shadowHalf = half * (1f - (0.35f * lift));
                var shadowColor = new Color32(255, 255, 255, (byte)(alpha * (1f - (0.6f * lift))));

                if (!_mesh.TryAdd(x - shadowHalf, groundY - shadowHalf, x + shadowHalf, groundY + shadowHalf, shadowColor, CellUv(ShadowCell)))
                    return false;

                // The coin: pops in, spins in the air, squashes for a moment on every landing, lies face up at rest.
                var scale = Mathf.Lerp(0.5f, 1f, Mathf.Clamp01(time / PopInTime));
                var squash = sinceLanding < SquashTime ? SquashAmount * (1f - (sinceLanding / SquashTime)) : 0f;
                var halfX = half * scale * (1f + squash);
                var halfY = half * scale * (1f - squash);
                var cell = firstCell + (airborne ? (int)((time * SpinRate) + spinPhase) % frames : 0);
                var centerY = groundY + height + (half * 0.6f) - (half * squash);
                var coinColor = new Color32(255, 255, 255, alpha);

                if (!_mesh.TryAdd(x - halfX, centerY - halfY, x + halfX, centerY + halfY, coinColor, CellUv(cell)))
                    return false;

                // One sparkle shortly after the coin comes to rest.
                if (!airborne && !isMeal && !isMana)
                {
                    var sparkTime = left - sparkDelay;

                    if (sparkTime >= 0f && sparkTime < SparkTime)
                    {
                        var sparkCell = SparkFirstCell + Mathf.Min(SparkFrames - 1, (int)(sparkTime / SparkTime * SparkFrames));
                        var sx = x - (half * 0.3f);
                        var sy = centerY + (half * 0.35f);

                        if (!_mesh.TryAdd(sx - half, sy - half, sx + half, sy + half, coinColor, CellUv(sparkCell)))
                            return false;
                    }
                }
            }

            return true;
        }

        private Vector4 CellUv(int cell)
        {
            var step = 1f / Mathf.Max(1, _config.CoinAtlasColumns);
            return new Vector4(cell * step, 0f, (cell + 1) * step, 1f);
        }

        /// <summary>Next pseudo-random value in [0, 1) of a coin's own stream (xorshift32).</summary>
        private static float Next(ref uint state)
        {
            if (state == 0u)
                state = 0x6D2B79F5u;

            state ^= state << 13;
            state ^= state >> 17;
            state ^= state << 5;

            return (state >> 8) * (1f / 16777216f);
        }

        private bool EnsureMesh()
        {
            if (_mesh != null)
                return true;

            if (_config == null || _config.CoinMaterial == null)
                return false;

            _mesh = new BatchedQuadMesh(
                "CoinBursts",
                _config.CoinMaterial,
                _config.CoinSortingOrder,
                Mathf.Max(1, _config.MaxCoinBursts) * Mathf.Max(1, _config.MaxCoinsPerBurst) * QuadsPerCoin);

            return true;
        }
    }
}
