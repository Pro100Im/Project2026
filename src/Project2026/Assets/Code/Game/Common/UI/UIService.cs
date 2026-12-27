using Cysharp.Threading.Tasks;
using System;
using System.Collections.Generic;
using System.Threading;
using UnityEngine;
using UnityEngine.UIElements;

namespace Code.Game.Common.UI
{
    public class UIService
    {
        // Space between a popup and the point it belongs to, in panel units.
        private const float PopupGap = 36f;

        // From the point to the near side of a popup beside it: clears a tower place.
        private const float PopupSideGap = 80f;

        // Keeps the close button, which sticks out of the popup's corner, on screen.
        private const float PopupEdgeMargin = 24f;

        private readonly List<VisualElement> _roots = new(4);
        private readonly List<VisualElement> _visualElements = new();
        private readonly Stack<VisualElement> _pickingStack = new();

        private readonly Dictionary<VisualElement, CancellationTokenSource> _activeTransitions = new();

        public void RegisterRoot(VisualElement root)
        {
            if (root == null || _roots.Contains(root))
                return;

            _roots.Add(root);
        }

        public void UnregisterRoot(VisualElement root)
        {
            if (root == null)
                return;

            _roots.Remove(root);
        }

        public async UniTask Hide(VisualElement element)
        {
            SetSubtreePickingInteractable(element, false);

            if (element.ClassListContains("hide"))
                return;

            await PlayTransition(element, true);
        }

        public async UniTask Show(VisualElement element)
        {
            if (element.ClassListContains("hide"))
                await PlayTransition(element, false);

            SetSubtreePickingInteractable(element, true);
        }

        private async UniTask PlayTransition(VisualElement element, bool isHiding)
        {
            if (_activeTransitions.TryGetValue(element, out var existingCts))
            {
                existingCts.Cancel();
                existingCts.Dispose();
            }

            var cts = new CancellationTokenSource();
            var tcs = new UniTaskCompletionSource();

            _activeTransitions[element] = cts;

            void OnTransitionEnd(TransitionEndEvent evt)
            {
                if (evt.stylePropertyNames.Contains("opacity"))
                {
                    element.UnregisterCallback<TransitionEndEvent>(OnTransitionEnd);
                    tcs.TrySetResult();
                }
            }

            element.RegisterCallback<TransitionEndEvent>(OnTransitionEnd);

            element.schedule.Execute(() =>
            {
                if (isHiding)
                    element.AddToClassList("hide");
                else
                    element.RemoveFromClassList("hide");
            });

            try
            {
                await tcs.Task.AttachExternalCancellation(cts.Token).Timeout(TimeSpan.FromSeconds(0.5f));
            }
            catch (OperationCanceledException)
            {
                element.UnregisterCallback<TransitionEndEvent>(OnTransitionEnd);
            }
            catch (TimeoutException)
            {
                element.UnregisterCallback<TransitionEndEvent>(OnTransitionEnd);
            }
            finally
            {
                if (_activeTransitions.TryGetValue(element, out var currentCts) && currentCts == cts)
                {
                    _activeTransitions.Remove(element);

                    cts.Dispose();
                }
            }
        }

        public bool HasComponent(VisualElement element, string className)
        {
            return element.ClassListContains(className);
        }

        // Puts the element above the screen point, centred on it and kept inside the root.
        public void MoveToScreenToPos(Vector2 screenPos, VisualElement root, VisualElement movementElement)
        {
            if (root.panel == null)
                return;

            var localPos = ScreenToPanel(root.panel, screenPos);
            var width = movementElement.resolvedStyle.width;
            var height = movementElement.resolvedStyle.height;
            var clampedX = Mathf.Clamp(localPos.x - width * 0.5f, 0, root.resolvedStyle.width - width);
            var clampedY = Mathf.Clamp(localPos.y - height - PopupGap, 0, root.resolvedStyle.height - height);

            movementElement.style.left = clampedX;
            movementElement.style.top = clampedY;
        }

        // Puts the element to the right of the screen point, or to the left when the right side has no room;
        // centred on the point vertically and kept inside the root.
        public void MoveBesideScreenPos(Vector2 screenPos, VisualElement root, VisualElement movementElement)
        {
            if (root.panel == null)
                return;

            var localPos = ScreenToPanel(root.panel, screenPos);
            var width = movementElement.resolvedStyle.width;
            var height = movementElement.resolvedStyle.height;
            var maxX = root.resolvedStyle.width - width - PopupEdgeMargin;
            var maxY = root.resolvedStyle.height - height - PopupEdgeMargin;

            var x = localPos.x + PopupSideGap;

            if (x > maxX)
                x = localPos.x - PopupSideGap - width;

            movementElement.style.left = Mathf.Clamp(x, PopupEdgeMargin, maxX);
            movementElement.style.top = Mathf.Clamp(localPos.y - height * 0.5f, PopupEdgeMargin, maxY);
        }

        public bool IsPointerOverUI(Vector2 screenPos)
        {
            for (var i = 0; i < _roots.Count; i++)
            {
                if (IsPointerOverUI(screenPos, _roots[i]))
                    return true;
            }

            return false;
        }

        public bool IsPointerOverUI(Vector2 screenPos, VisualElement element)
        {
            _visualElements.Clear();

            var panel = element.panel;

            if (panel == null)
                return false;

            panel.PickAll(ScreenToPanel(panel, screenPos), _visualElements);

            for (var i = 0; i < _visualElements.Count; i++)
            {
                var el = _visualElements[i];

                if (el.pickingMode == PickingMode.Position && !IsUnderHidden(el))
                    return true;
            }

            return false;
        }

        // Screen pixels (origin bottom left) to panel units (origin top left): a scaled panel is not 1:1.
        private static Vector2 ScreenToPanel(IPanel panel, Vector2 screenPos) =>
            RuntimePanelUtils.ScreenToPanel(panel, new Vector2(screenPos.x, Screen.height - screenPos.y));

        private static bool IsUnderHidden(VisualElement element)
        {
            for (var current = element; current != null; current = current.parent)
            {
                if (current.ClassListContains("hide"))
                    return true;
            }

            return false;
        }

        private void SetSubtreePickingInteractable(VisualElement root, bool interactable)
        {
            _pickingStack.Clear();
            _pickingStack.Push(root);

            while (_pickingStack.Count > 0)
            {
                var element = _pickingStack.Pop();

                if (interactable && element != root && element.ClassListContains("hide"))
                    continue;

                if (interactable)
                {
                    if (element.userData is PickingMode storedMode)
                    {
                        element.pickingMode = storedMode;
                        element.userData = null;
                    }
                }
                else if (element.pickingMode == PickingMode.Position)
                {
                    element.userData = PickingMode.Position;
                    element.pickingMode = PickingMode.Ignore;
                }

                var childCount = element.childCount;
                for (var i = 0; i < childCount; i++)
                    _pickingStack.Push(element[i]);
            }
        }
    }
}
