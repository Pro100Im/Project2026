using UnityEngine;
using UnityEngine.UIElements;

namespace Code.Game.Common.UI
{
    // Lets the mouse drag the content of a ScrollView, also when the press starts on a button inside it.
    // A short press stays a click; past the threshold the scroll view takes the pointer and the click is cancelled.
    // Touches are left to the ScrollView: it already drags by finger, with inertia.
    public sealed class ScrollDragManipulator : Manipulator
    {
        // Panel units the pointer travels before a press becomes a drag.
        private const float Threshold = 12f;

        private ScrollView _scroll;
        private VisualElement _pressed;

        private Vector2 _startPosition;
        private Vector2 _startOffset;

        private int _pointerId = -1;
        private bool _dragging;

        protected override void RegisterCallbacksOnTarget()
        {
            _scroll = (ScrollView)target;

            _scroll.RegisterCallback<PointerDownEvent>(OnPointerDown, TrickleDown.TrickleDown);
            _scroll.RegisterCallback<PointerMoveEvent>(OnPointerMove, TrickleDown.TrickleDown);
            _scroll.RegisterCallback<PointerUpEvent>(OnPointerUp, TrickleDown.TrickleDown);
            _scroll.RegisterCallback<PointerCancelEvent>(OnPointerCancel, TrickleDown.TrickleDown);
            _scroll.RegisterCallback<PointerCaptureOutEvent>(OnCaptureOut);
        }

        protected override void UnregisterCallbacksFromTarget()
        {
            Stop();

            _scroll.UnregisterCallback<PointerDownEvent>(OnPointerDown, TrickleDown.TrickleDown);
            _scroll.UnregisterCallback<PointerMoveEvent>(OnPointerMove, TrickleDown.TrickleDown);
            _scroll.UnregisterCallback<PointerUpEvent>(OnPointerUp, TrickleDown.TrickleDown);
            _scroll.UnregisterCallback<PointerCancelEvent>(OnPointerCancel, TrickleDown.TrickleDown);
            _scroll.UnregisterCallback<PointerCaptureOutEvent>(OnCaptureOut);
        }

        private void OnPointerDown(PointerDownEvent evt)
        {
            if (evt.pointerType != UnityEngine.UIElements.PointerType.mouse || evt.button != 0)
                return;

            var pressed = evt.target as VisualElement;

            if (pressed == null || pressed.GetFirstOfType<Scroller>() != null)
                return;

            Stop();

            _pointerId = evt.pointerId;
            _startPosition = evt.position;
            _startOffset = _scroll.scrollOffset;

            // A pressed button captures the pointer, and its events may then skip the scroll view.
            // Handling a move twice is harmless: the offset is counted from the start of the drag.
            if (pressed != _scroll)
            {
                _pressed = pressed;
                _pressed.RegisterCallback<PointerMoveEvent>(OnPointerMove, TrickleDown.TrickleDown);
                _pressed.RegisterCallback<PointerUpEvent>(OnPointerUp, TrickleDown.TrickleDown);
            }
        }

        private void OnPointerMove(PointerMoveEvent evt)
        {
            if (evt.pointerId != _pointerId)
                return;

            // Released outside the window or over another element.
            if ((evt.pressedButtons & 1) == 0)
            {
                Stop();
                return;
            }

            var delta = (Vector2)evt.position - _startPosition;

            if (_scroll.mode == ScrollViewMode.Horizontal)
                delta.y = 0f;
            else if (_scroll.mode == ScrollViewMode.Vertical)
                delta.x = 0f;

            if (!_dragging)
            {
                if (delta.sqrMagnitude < Threshold * Threshold)
                    return;

                _dragging = true;
                _scroll.CapturePointer(_pointerId);
            }

            // The scrollers clamp it to the content.
            _scroll.scrollOffset = _startOffset - delta;
        }

        private void OnPointerUp(PointerUpEvent evt)
        {
            if (evt.pointerId == _pointerId)
                Stop();
        }

        private void OnPointerCancel(PointerCancelEvent evt)
        {
            if (evt.pointerId == _pointerId)
                Stop();
        }

        // Bubbles up from the buttons too: theirs is the capture the drag has just taken over.
        private void OnCaptureOut(PointerCaptureOutEvent evt)
        {
            if (evt.target == _scroll && evt.pointerId == _pointerId)
                Stop();
        }

        private void Stop()
        {
            if (_pressed != null)
            {
                _pressed.UnregisterCallback<PointerMoveEvent>(OnPointerMove, TrickleDown.TrickleDown);
                _pressed.UnregisterCallback<PointerUpEvent>(OnPointerUp, TrickleDown.TrickleDown);
                _pressed = null;
            }

            var pointerId = _pointerId;
            _pointerId = -1;
            _dragging = false;

            if (pointerId >= 0 && _scroll.HasPointerCapture(pointerId))
                _scroll.ReleasePointer(pointerId);
        }
    }
}
