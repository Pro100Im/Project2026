using Code.Game.Features.Target.Services;
using Entitas;
using System.Collections.Generic;
using UnityEngine;

namespace Code.Game.Features.Ability.Systems
{
    /// <summary>
    /// Drives the aiming marker (AbilityAimView) while a spell is being aimed: it follows the pointer, the circle
    /// turns and breathes, the wand taps the book, the mouse cursor is hidden. Runs on unscaled time, so the
    /// game speed does not change it.
    /// </summary>
    public class AbilityTargetingPreviewSystem : IExecuteSystem, ITearDownSystem
    {
        private const float ShowDuration = 0.25f;
        private const float HideDuration = 0.15f;
        private const float RingSpeed = 18f;       // degrees per second
        private const float StarSpeed = -30f;
        private const float PulseSpeed = 3.2f;
        private const float PulseSize = 0.025f;
        private const float CastFps = 11f;
        private const float Overshoot = 1.70158f;  // the usual "back" ease

        private readonly IGroup<GameEntity> _targeting;
        private readonly IGroup<MetaEntity> _rangeViews;
        private readonly IGroup<MetaEntity> _aimViews;
        private readonly IGroup<InputEntity> _pointers;

        private readonly List<GameEntity> _targetingBuffer = new(2);
        private readonly List<InputEntity> _pointersBuffer = new(1);

        private float _appear;
        private float _time;
        private Vector3 _position;
        private float _radius;
        private bool _cursorHidden;

        public AbilityTargetingPreviewSystem()
        {
            _targeting = Contexts.sharedInstance.game.GetGroup(GameMatcher
                .AllOf(
                    GameMatcher.AbilityTargeting,
                    GameMatcher.AbilityRadius)
                .NoneOf(GameMatcher.Destructed));

            _rangeViews = Contexts.sharedInstance.meta.GetGroup(MetaMatcher.UnitRangeView);
            _aimViews = Contexts.sharedInstance.meta.GetGroup(MetaMatcher.AbilityAimView);

            _pointers = Contexts.sharedInstance.input.GetGroup(InputMatcher
                .AllOf(
                    InputMatcher.PointerState,
                    InputMatcher.WorldPointerInput)
                .NoneOf(InputMatcher.Destructed));
        }

        public void Execute()
        {
            var aimView = _aimViews.GetSingleEntity();

            if (aimView == null)
                return;

            var view = aimView.abilityAimView.Value;
            var rangeView = _rangeViews.GetSingleEntity();
            var targeting = _targeting.GetEntities(_targetingBuffer);
            var pointers = _pointers.GetEntities(_pointersBuffer);
            var aiming = targeting.Count > 0 && pointers.Count > 0;
            var deltaTime = Time.unscaledDeltaTime;

            if (aiming)
            {
                var ability = targeting[0];

                if (!ability.isAbilityRangeShowed)
                {
                    ability.isAbilityRangeShowed = true;
                    HideUnitRange(rangeView);
                    _time = 0f;
                }

                _position = pointers[0].worldPointerInput.Value;
                _radius = ability.abilityRadius.Value * TargetService.CellSize;
                _appear = Mathf.Min(1f, _appear + deltaTime / ShowDuration);
                SetCursorHidden(true);
            }
            else
            {
                SetCursorHidden(false);

                if (rangeView != null && rangeView.isAbilityRangeShowed)
                    rangeView.isAbilityRangeShowed = false;

                if (_appear <= 0f)
                    return;

                _appear = Mathf.Max(0f, _appear - deltaTime / HideDuration);

                if (_appear <= 0f)
                {
                    view.Hide();
                    return;
                }
            }

            _time += deltaTime;

            // Pops in with a small overshoot, shrinks straight back out.
            var scale = aiming ? OutBack(_appear) : _appear;
            scale *= 1f + PulseSize * Mathf.Sin(_time * PulseSpeed);

            var frame = (int)(_time * CastFps) % view.CastFrameCount;

            view.Apply(_position, _radius, scale, _appear, _time * RingSpeed, _time * StarSpeed, frame);
        }

        public void TearDown() => SetCursorHidden(false);

        // The unit range circle gives way to the aiming marker and stays off until a unit is picked again.
        private static void HideUnitRange(MetaEntity rangeView)
        {
            if (rangeView == null)
                return;

            if (rangeView.isUnitRangeShowed)
            {
                rangeView.unitRangeView.Value.HideRangeView();
                rangeView.isUnitRangeShowed = false;
            }

            if (rangeView.hasTargetId)
                rangeView.RemoveTargetId();

            rangeView.isAbilityRangeShowed = true;
        }

        private void SetCursorHidden(bool hidden)
        {
            if (_cursorHidden == hidden)
                return;

            _cursorHidden = hidden;
            Cursor.visible = !hidden;
        }

        private static float OutBack(float t)
        {
            t -= 1f;

            return (t * t * ((Overshoot + 1f) * t + Overshoot)) + 1f;
        }
    }
}
