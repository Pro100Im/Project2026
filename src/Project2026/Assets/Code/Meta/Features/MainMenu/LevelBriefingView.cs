using Code.Game.Common.Entity;
using Code.Game.Common.UI;
using Code.Meta.Features.Town;
using Cysharp.Threading.Tasks;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Code.Meta.UI.MainMenu
{
    /// <summary>
    /// Passive view: the scouts' report on a sheet over the map. Which level it is about lives in ECS (LevelBriefingNode).
    /// </summary>
    public sealed class LevelBriefingView
    {
        public const int MaxCards = 8;

        private readonly UIService _uiService;
        private readonly VisualElement _root;
        private readonly Label _title;
        private readonly Label _waves;
        private readonly Label _description;
        private readonly CardView[] _cards = new CardView[MaxCards];

        private string _nodeId;
        private int _visibilityVersion;

        public LevelBriefingView(VisualElement document, UIService uiService)
        {
            _uiService = uiService;
            _root = document.Q<VisualElement>("LevelBriefing");
            _title = _root.Q<Label>("LevelBriefingTitle");
            _waves = _root.Q<Label>("LevelBriefingWaves");
            _description = _root.Q<Label>("LevelBriefingDescription");

            var cards = _root.Q<VisualElement>("LevelBriefingCards");

            for (var i = 0; i < _cards.Length; i++)
                _cards[i] = new CardView(cards);

            // The view dies together with the document, so these are never unsubscribed.
            _root.Q<Button>("LevelBriefingCloseButton").clickable.clicked += CloseRequest;
            _root.Q<Button>("LevelBriefingBestiaryButton").clickable.clicked += BestiaryRequest;
            _root.Q<Button>("LevelBriefingBattleButton").clickable.clicked += BattleRequest;
            _root.Q<VisualElement>("LevelBriefingScrim").RegisterCallback<ClickEvent>(_ => CloseRequest());

            _root.style.display = DisplayStyle.None;
            _uiService.Hide(_root).Forget();
        }

        public void Set(string nodeId, string title, string waves, string description, List<Card> cards)
        {
            _nodeId = nodeId;
            _title.text = title;
            _waves.text = waves;
            _description.text = description;

            for (var i = 0; i < _cards.Length; i++)
                _cards[i].Set(i < cards.Count ? cards[i] : default);
        }

        public void Show()
        {
            _visibilityVersion++;
            _root.style.display = DisplayStyle.Flex;
            _uiService.Show(_root).Forget();
        }

        public void Hide() => HideAsync(++_visibilityVersion).Forget();

        private async UniTaskVoid HideAsync(int version)
        {
            await _uiService.Hide(_root);

            if (version == _visibilityVersion)
                _root.style.display = DisplayStyle.None;
        }

        private static void CloseRequest() => CreateInputEntity.Empty().isLevelBriefingCloseRequested = true;

        // The book belongs to the town scene, which is always loaded next to the menu; its panel is drawn over the map.
        private static void BestiaryRequest()
        {
            var request = CreateInputEntity.Empty();
            request.isTownBestiaryMenuToggleRequested = true;
            request.isInput = true;
        }

        private void BattleRequest() => CreateInputEntity.Empty().AddLevelNodeChooseRequested(_nodeId);

        // Default value: an unused place.
        public readonly struct Card
        {
            public Card(Sprite portrait, string title, string amount, bool discovered)
            {
                Portrait = portrait;
                Title = title;
                Amount = amount;
                Discovered = discovered;
            }

            public Sprite Portrait { get; }
            public string Title { get; }
            public string Amount { get; }
            public bool Discovered { get; }
        }

        private sealed class CardView
        {
            private readonly VisualElement _root;
            private readonly Image _portrait;
            private readonly Label _title;
            private readonly Label _amount;

            public CardView(VisualElement parent)
            {
                _root = TownBestiaryMenu.Create("briefing-card", parent);

                var frame = TownBestiaryMenu.Create("briefing-card__frame", _root);
                TownBestiaryMenu.Create("chrome", frame);

                _portrait = new Image { pickingMode = PickingMode.Ignore, scaleMode = ScaleMode.ScaleToFit };
                _portrait.AddToClassList("briefing-card__portrait");
                frame.Add(_portrait);

                _title = TownBestiaryMenu.CreateLabel("briefing-card__title", _root);
                _amount = TownBestiaryMenu.CreateLabel("briefing-card__amount", _root);
            }

            public void Set(Card card)
            {
                _root.style.display = card.Amount != null ? DisplayStyle.Flex : DisplayStyle.None;
                _portrait.sprite = card.Portrait;
                _portrait.tintColor = card.Discovered ? Color.white : Color.black; // not killed yet: a silhouette
                _title.text = card.Title;
                _amount.text = card.Amount;
            }
        }
    }
}
