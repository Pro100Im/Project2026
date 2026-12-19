using UnityEngine;
using UnityEngine.UIElements;

namespace Code.Meta.Features.Game
{
    /// <summary>
    /// The defeat backdrop: grit and pebbles crumble chaotically from the top and the side walls of the screen.
    /// Bursts come at random places and moments and in random sizes, now and then a whole clump gives way;
    /// dust flutters on a jittery draft. Drawn like the paper UI (navy ink outlines), with vectors only, in one
    /// generateVisualContent pass. <see cref="Play"/> starts it with a big pour; <see cref="Stop"/> freezes it.
    /// Everything is preallocated, so a frame allocates nothing on the managed heap.
    /// </summary>
    public sealed class CrumblingWallsElement : VisualElement
    {
        private const float MaxStep = 0.05f;

        private const int MaxParticles = 160;
        private const int OpeningBurst = 55;
        private const float ChunkGravity = 950f;
        private const float DustGravity = 120f;
        private const float DustJitter = 260f;    // px/s² of random draft on dust
        private const float MinBurstGap = 0.03f;  // seconds between bursts
        private const float MaxBurstGap = 0.35f;
        private const float ClumpChance = 0.12f;  // a burst is a big clump giving way
        private const float SideChance = 0.25f;   // a burst comes off a side wall

        private static readonly Color Ink = new(0.12f, 0.14f, 0.25f, 1f);

        private static readonly Color[] Stones =
        {
            new(0.62f, 0.58f, 0.55f, 1f),
            new(0.72f, 0.65f, 0.56f, 1f),
            new(0.50f, 0.47f, 0.47f, 1f),
            new(0.58f, 0.50f, 0.42f, 1f),
        };

        private static readonly Color[] Dusts =
        {
            new(0.80f, 0.74f, 0.64f, 0.75f),
            new(0.66f, 0.62f, 0.58f, 0.65f),
            new(0.72f, 0.64f, 0.52f, 0.55f),
        };

        private struct Particle
        {
            public bool Active;
            public bool Chunk;
            public Vector2 Position;
            public Vector2 Velocity;
            public float Angle;
            public float Spin;
            public float Size;
            public int Color;
            public float R0, R1, R2, R3, R4; // chunk outline radii (of Size)
        }

        private readonly Particle[] _particles = new Particle[MaxParticles];
        private readonly IVisualElementScheduledItem _tick;
        private readonly System.Random _random = new(4093);

        private float _lastTime;
        private float _age;
        private float _nextBurst;
        private bool _openingDone;

        public CrumblingWallsElement()
        {
            pickingMode = PickingMode.Ignore;
            AddToClassList("battle-crumble");

            generateVisualContent += Draw;

            _tick = schedule.Execute(Tick).Every(16);
            _tick.Pause();
        }

        public void Play()
        {
            for (var i = 0; i < _particles.Length; i++)
                _particles[i].Active = false;

            _age = 0f;
            _nextBurst = 0.4f;
            _openingDone = false;
            _lastTime = Time.unscaledTime;
            _tick.Resume();
            MarkDirtyRepaint();
        }

        public void Stop() => _tick.Pause();

        private void Tick()
        {
            var now = Time.unscaledTime;
            var dt = Mathf.Min(now - _lastTime, MaxStep);
            _lastTime = now;

            var rect = contentRect;

            if (dt <= 0f || rect.width <= 1f || rect.height <= 1f)
                return;

            _age += dt;

            if (!_openingDone && _age > 0.1f)
            {
                _openingDone = true;

                for (var i = 0; i < OpeningBurst; i++)
                    SpawnTop(Range(0f, rect.width), _random.Next(3) == 0, Range(0f, 0.6f));
            }

            _nextBurst -= dt;

            while (_nextBurst <= 0f)
            {
                // Skewed toward short gaps: mostly a patter, sometimes a lull.
                var t = Range(0f, 1f);
                _nextBurst += Mathf.Lerp(MinBurstGap, MaxBurstGap, t * t);
                Burst(rect);
            }

            for (var i = 0; i < _particles.Length; i++)
            {
                ref var p = ref _particles[i];

                if (!p.Active)
                    continue;

                if (p.Chunk)
                {
                    p.Velocity.y += ChunkGravity * dt;
                }
                else
                {
                    p.Velocity.y += DustGravity * dt;
                    p.Velocity.x += Range(-DustJitter, DustJitter) * dt;
                    p.Velocity.x *= 1f - (1.2f * dt);
                    p.Velocity.y = Mathf.Min(p.Velocity.y, 140f); // dust never plummets
                }

                p.Position += p.Velocity * dt;
                p.Angle += p.Spin * dt;

                if (p.Position.y > rect.height + 24f || p.Position.x < -40f || p.Position.x > rect.width + 40f)
                    p.Active = false;
            }

            MarkDirtyRepaint();
        }

        private void Burst(Rect rect)
        {
            var clump = Range(0f, 1f) < ClumpChance;
            var count = clump ? _random.Next(14, 26) : _random.Next(1, 7);
            var spread = clump ? Range(30f, 70f) : Range(4f, 26f);

            if (Range(0f, 1f) < SideChance)
            {
                // Off a side wall: pops inward, then falls.
                var left = _random.Next(2) == 0;
                var y = Range(0.02f, 0.6f) * rect.height;

                for (var i = 0; i < count; i++)
                    SpawnSide(left, rect.width, y + Range(-spread, spread), Chance(clump ? 0.5f : 0.35f));

                return;
            }

            var x = Range(0f, rect.width);

            for (var i = 0; i < count; i++)
                SpawnTop(x + Range(-spread, spread), Chance(clump ? 0.5f : 0.35f), 0f);
        }

        private void SpawnTop(float x, bool chunk, float dropDelay)
        {
            ref var p = ref Take(chunk);

            if (!p.Active)
                return;

            // A negative start height staggers the pour without a timer.
            p.Position = new Vector2(x, Range(-14f, -4f) - (dropDelay * 400f));
            p.Velocity = chunk
                ? new Vector2(Range(-90f, 90f), Range(-60f, 120f))
                : new Vector2(Range(-60f, 60f), Range(0f, 60f));
        }

        private void SpawnSide(bool left, float width, float y, bool chunk)
        {
            ref var p = ref Take(chunk);

            if (!p.Active)
                return;

            var inward = left ? 1f : -1f;

            p.Position = new Vector2(left ? Range(-8f, 0f) : width + Range(0f, 8f), y);
            p.Velocity = new Vector2(inward * Range(30f, chunk ? 220f : 120f), Range(-120f, 40f));
        }

        private ref Particle Take(bool chunk)
        {
            for (var i = 0; i < _particles.Length; i++)
            {
                ref var p = ref _particles[i];

                if (p.Active)
                    continue;

                p.Active = true;
                p.Chunk = chunk;
                p.Angle = Range(0f, Mathf.PI * 2f);
                p.Spin = chunk ? Range(-9f, 9f) : 0f;
                // Mostly small grit, sometimes a fat lump.
                var s = Range(0f, 1f);
                p.Size = chunk ? Mathf.Lerp(4f, 14f, s * s * s) : Range(1.2f, 3.8f);
                p.Color = _random.Next(chunk ? Stones.Length : Dusts.Length);
                p.R0 = Range(0.6f, 1f);
                p.R1 = Range(0.6f, 1f);
                p.R2 = Range(0.6f, 1f);
                p.R3 = Range(0.6f, 1f);
                p.R4 = Range(0.6f, 1f);
                return ref p;
            }

            // Pool is full: hand back an inactive scratch particle, so the caller skips it.
            _overflow.Active = false;
            return ref _overflow;
        }

        // Never drawn: the target of Take when the pool is full.
        private Particle _overflow;

        private bool Chance(float chance) => Range(0f, 1f) < chance;

        private float Range(float min, float max) => min + ((float)_random.NextDouble() * (max - min));

        private void Draw(MeshGenerationContext context)
        {
            var painter = context.painter2D;
            painter.lineJoin = LineJoin.Round;

            for (var i = 0; i < _particles.Length; i++)
            {
                ref var p = ref _particles[i];

                if (!p.Active)
                    continue;

                if (!p.Chunk)
                {
                    painter.fillColor = Dusts[p.Color];
                    painter.BeginPath();
                    painter.Arc(p.Position, p.Size, Angle.Degrees(0f), Angle.Degrees(360f));
                    painter.Fill();
                    continue;
                }

                // A lumpy pentagon pebble with an ink outline.
                painter.BeginPath();
                painter.MoveTo(Corner(p, 0, p.R0));
                painter.LineTo(Corner(p, 1, p.R1));
                painter.LineTo(Corner(p, 2, p.R2));
                painter.LineTo(Corner(p, 3, p.R3));
                painter.LineTo(Corner(p, 4, p.R4));
                painter.ClosePath();

                painter.fillColor = Stones[p.Color];
                painter.Fill();

                painter.strokeColor = Ink;
                painter.lineWidth = p.Size > 8f ? 2.5f : 1.8f;
                painter.Stroke();
            }
        }

        private static Vector2 Corner(in Particle p, int index, float radius)
        {
            var angle = p.Angle + (index * (Mathf.PI * 2f / 5f));
            return p.Position + (new Vector2(Mathf.Cos(angle), Mathf.Sin(angle)) * (p.Size * radius));
        }
    }
}
