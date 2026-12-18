using Code.Game.Features.Audio;
using UnityEngine.UIElements;

namespace Code.Meta.UI.Common
{
    /// <summary>Plays the UI click sound for every Button under a document root (one handler per root).</summary>
    public static class UiClickSound
    {
        private const string MarkerClass = "ui-click-sound";

        private static readonly EventCallback<ClickEvent> OnClick = HandleClick;

        public static void Attach(VisualElement root)
        {
            if (root == null || root.ClassListContains(MarkerClass))
                return;

            root.AddToClassList(MarkerClass);
            root.RegisterCallback(OnClick, TrickleDown.TrickleDown);
        }

        private static void HandleClick(ClickEvent evt)
        {
            for (var element = evt.target as VisualElement; element != null; element = element.parent)
            {
                if (element is Button button)
                {
                    if (button.enabledInHierarchy)
                        AudioRequests.Play(SoundId.UiClick);

                    return;
                }
            }
        }
    }
}
