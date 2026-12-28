using System.Collections.Generic;
using Code.Game.Common.UI;
using Code.Meta.Features.Game;
using UnityEngine;
using UnityEngine.UIElements;
using VContainer;

namespace Code.Game.Features.Exchequer
{
    public class GameExchequerView : MonoBehaviour
    {
        private const float PopDuration = 0.15f;
        private const long GainShowMs = 900;
        private const string GainShowClass = "hud-gain--show";
        private static readonly Scale NormalScale = new(Vector2.one);
        private static readonly Scale PoppedScale = new(new Vector2(1.15f, 1.15f));

        private GameScreen _gameScreen;

        private Label _mealScore;
        private Label _manaScore;
        private Label _goldScore;

        private int _mealValue;
        private int _manaValue;
        private int _goldValue;

        private IVisualElementScheduledItem _mealPopReset;
        private IVisualElementScheduledItem _manaPopReset;
        private IVisualElementScheduledItem _goldPopReset;

        private GainLabel _mealGain;
        private GainLabel _manaGain;
        private GainLabel _goldGain;

        [Inject]
        public void Construct(GameScreen gameScreen)
        {
            _gameScreen = gameScreen;
        }

        private void Start()
        {
            _mealScore = _gameScreen.GetLabel("MealScoreValue");
            _manaScore = _gameScreen.GetLabel("ManaScoreValue");
            _goldScore = _gameScreen.GetLabel("GoldScoreValue");

            _mealGain = new GainLabel(_gameScreen.GetLabel("MealGainValue"));
            _manaGain = new GainLabel(_gameScreen.GetLabel("ManaGainValue"));
            _goldGain = new GainLabel(_gameScreen.GetLabel("GoldGainValue"));

            SetupPopTransition(_mealScore);
            SetupPopTransition(_manaScore);
            SetupPopTransition(_goldScore);

            _mealScore.text = NumberStrings.Get(_mealValue);
            _manaScore.text = NumberStrings.Get(_manaValue);
            _goldScore.text = NumberStrings.Get(_goldValue);
        }

        // Starting balance, without the pop; may come before Start, so the labels can still be null.
        public void SetStart(int meal, int mana, int gold)
        {
            _mealValue = meal;
            _manaValue = mana;
            _goldValue = gold;

            if (_mealScore != null) _mealScore.text = NumberStrings.Get(meal);
            if (_manaScore != null) _manaScore.text = NumberStrings.Get(mana);
            if (_goldScore != null) _goldScore.text = NumberStrings.Get(gold);
        }

        public void SetMeal(int value)
        {
            if (value != _mealValue)
                _mealPopReset = PlayPopAnimation(_mealScore, _mealPopReset);

            if (value > _mealValue)
                _mealGain?.Show(value - _mealValue);

            _mealValue = value;
            _mealScore.text = NumberStrings.Get(value);
        }

        public void SetMana(int value)
        {
            if (value != _manaValue)
                _manaPopReset = PlayPopAnimation(_manaScore, _manaPopReset);

            if (value > _manaValue)
                _manaGain?.Show(value - _manaValue);

            _manaValue = value;
            _manaScore.text = NumberStrings.Get(value);
        }

        public void SetGold(int value)
        {
            if (value != _goldValue)
                _goldPopReset = PlayPopAnimation(_goldScore, _goldPopReset);

            if (value > _goldValue)
                _goldGain?.Show(value - _goldValue);

            _goldValue = value;
            _goldScore.text = NumberStrings.Get(value);
        }

        private static void SetupPopTransition(VisualElement element)
        {
            element.style.transitionProperty = new List<StylePropertyName> { "scale" };
            element.style.transitionDuration = new List<TimeValue> { new(PopDuration, TimeUnit.Second) };
            element.style.transitionTimingFunction = new List<EasingFunction> { EasingMode.EaseOutSine };
        }

        private static IVisualElementScheduledItem PlayPopAnimation(VisualElement element, IVisualElementScheduledItem pendingReset)
        {
            pendingReset?.Pause();

            element.style.scale = PoppedScale;

            return element.schedule
                .Execute(() => element.style.scale = NormalScale)
                .StartingIn((long)(PopDuration * 1000));
        }

        private void OnDestroy()
        {
            _mealPopReset?.Pause();
            _manaPopReset?.Pause();
            _goldPopReset?.Pause();
            _mealGain?.Stop();
            _manaGain?.Stop();
            _goldGain?.Stop();
        }

        /// <summary>"+N" under a counter: gains that come while it is shown add up.</summary>
        private sealed class GainLabel
        {
            private readonly Label _label;
            private readonly IVisualElementScheduledItem _hide;
            private int _sum;

            public GainLabel(Label label)
            {
                _label = label;
                // One scheduled item for the whole battle: restarted on every gain, no closure per gain.
                _hide = label.schedule.Execute(Hide);
                _hide.Pause();
            }

            public void Show(int amount)
            {
                _sum += amount;
                _label.text = NumberStrings.GetPlus(_sum);
                _label.AddToClassList(GainShowClass);
                _hide.ExecuteLater(GainShowMs);
            }

            public void Stop() => _hide.Pause();

            private void Hide()
            {
                _sum = 0;
                _label.RemoveFromClassList(GainShowClass);
            }
        }
    }
}
