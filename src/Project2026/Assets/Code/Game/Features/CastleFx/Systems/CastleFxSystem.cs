using Code.Game.Common.Time;
using Entitas;
using UnityEngine;

namespace Code.Game.Features.CastleFx.Systems
{
    /// <summary>
    /// Plays the castle's effect slots for its damage stage (loops: smoke, torches, fires; once: explosions, collapse
    /// dust), makes it breathe and shakes it on a new stage. Runs on game time (stops on pause); a dead castle runs on
    /// real time so its fall plays through the defeat pause.
    /// </summary>
    public class CastleFxSystem : IExecuteSystem
    {
        private const float PhaseStep = 0.37f;
        private const float ShakeFrequencyX = 37f;
        private const float ShakeFrequencyY = 29f;

        private readonly ITimeService _timeService;

        private readonly IGroup<GameEntity> _castles;

        public CastleFxSystem(ITimeService timeService)
        {
            _timeService = timeService;

            _castles = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.CastleFx,
                    GameMatcher.CastleFxState,
                    GameMatcher.CastleFxSlots));
        }

        public void Execute()
        {
            // One castle per level; GetSingleEntity does not allocate an enumerator.
            var castle = _castles.GetSingleEntity();

            if (castle == null)
                return;

            var state = castle.castleFxState;

            if (state.Stage < 0)
                return;

            var deltaTime = castle.isDead ? _timeService.DeltaTime : _timeService.GameDeltaTime;

            state.Time += deltaTime;
            state.StageTime += deltaTime;

            // The killing blow starts a hit flash, then the defeat pause stops HitReactionFeature: finish it here,
            // or the ruins stay on a flash material.
            if (castle.isDead && castle.hasHitReaction && castle.hitReaction.Value != null)
                castle.hitReaction.Value.Tick(deltaTime);

            var fx = castle.castleFx;
            var slots = castle.castleFxSlots;

            UpdateSlots(fx, slots, state);
            UpdateMotion(castle, fx, slots, state);
        }

        private static void UpdateSlots(CastleFx fx, CastleFxSlots view, CastleFxState state)
        {
            var slots = fx.Slots;
            var renderers = view.Renderers;

            if (slots == null || renderers == null)
                return;

            var count = Mathf.Min(slots.Length, renderers.Length);

            for (var i = 0; i < count; i++)
            {
                var renderer = renderers[i];

                if (renderer == null)
                    continue;

                var frame = SlotFrame(slots[i], i, state);

                if (frame == null)
                {
                    if (renderer.enabled)
                        renderer.enabled = false;

                    continue;
                }

                if (!renderer.enabled)
                {
                    renderer.color = slots[i].Tint;
                    renderer.enabled = true;
                }

                if (renderer.sprite != frame)
                    renderer.sprite = frame;
            }
        }

        private static Sprite SlotFrame(CastleFxSlot slot, int index, CastleFxState state)
        {
            var frames = slot.Frames;

            if (frames == null || frames.Length == 0 || slot.Fps <= 0f)
                return null;

            if (slot.Once)
            {
                if (slot.FromStage < state.BurstFrom || slot.FromStage > state.Stage)
                    return null;

                var time = state.StageTime - slot.Delay;

                if (time < 0f)
                    return null;

                var frame = (int)(time * slot.Fps);

                return frame < frames.Length ? frames[frame] : null;
            }

            if (state.Stage < slot.FromStage || (slot.ToStage >= 0 && state.Stage > slot.ToStage))
                return null;

            // Slots are out of step with each other.
            var loopIndex = (int)((state.Time * slot.Fps) + (index * PhaseStep * frames.Length));

            return frames[loopIndex % frames.Length];
        }

        private static void UpdateMotion(GameEntity castle, CastleFx fx, CastleFxSlots view, CastleFxState state)
        {
            var motion = view.Motion;

            if (motion == null)
                return;

            // Breathing, still once the castle has fallen.
            var breath = castle.isDead ? 0f : fx.BreathAmplitude * Mathf.Sin(2f * Mathf.PI * fx.BreathSpeed * state.Time);
            motion.localScale = new Vector3(1f - (breath * 0.5f), 1f + breath, 1f);

            var offset = Vector3.zero;
            var shakes = fx.StageShakes;

            if (shakes != null && state.Stage < shakes.Length)
            {
                var shake = shakes[state.Stage];

                if (shake != null && shake.Duration > 0f && state.StageTime < shake.Duration)
                {
                    var fade = 1f - (state.StageTime / shake.Duration);
                    var amplitude = shake.Amplitude * fade * fade;

                    offset = new Vector3(
                        amplitude * Mathf.Sin(state.StageTime * ShakeFrequencyX),
                        amplitude * Mathf.Cos(state.StageTime * ShakeFrequencyY),
                        0f);
                }
            }

            motion.localPosition = view.MotionRest + offset;
        }
    }
}
