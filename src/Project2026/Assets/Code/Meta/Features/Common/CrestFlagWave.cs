using UnityEngine.UIElements;

namespace Code.Meta.UI.Common
{
    /// <summary>
    /// Steps the baked wave frames of the two crest flags (.crest__flag--f0..f7 in GlobalStyle.uss).
    /// The right flag runs half a cycle behind the left one. Passive: only swaps classes, allocates nothing per frame.
    /// </summary>
    public sealed class CrestFlagWave
    {
        private const int Frames = 8;
        private const long FrameMs = 120;

        private static readonly string[] FrameClasses =
        {
            "crest__flag--f0", "crest__flag--f1", "crest__flag--f2", "crest__flag--f3",
            "crest__flag--f4", "crest__flag--f5", "crest__flag--f6", "crest__flag--f7"
        };

        private readonly VisualElement _left;
        private readonly VisualElement _right;
        private readonly IVisualElementScheduledItem _tick;
        private int _frame;

        public CrestFlagWave(VisualElement crest)
        {
            _left = crest.Q(className: "crest__flag--left");
            _right = crest.Q(className: "crest__flag--right");

            if (_left == null || _right == null)
                return;

            _tick = crest.schedule.Execute(Step).Every(FrameMs);
            _tick.Pause();
        }

        public void SetRunning(bool running)
        {
            if (_tick == null)
                return;

            if (running)
                _tick.Resume();
            else
                _tick.Pause();
        }

        private void Step(TimerState timer)
        {
            var next = (_frame + 1) % Frames;
            Swap(_left, _frame, next);
            Swap(_right, (_frame + Frames / 2) % Frames, (next + Frames / 2) % Frames);
            _frame = next;
        }

        private static void Swap(VisualElement flag, int from, int to)
        {
            flag.RemoveFromClassList(FrameClasses[from]);
            flag.AddToClassList(FrameClasses[to]);
        }
    }
}
